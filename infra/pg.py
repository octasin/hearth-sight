"""PostgreSQL lifecycle management.

Does NOT inherit InfraModule. PG operations manage OS-level processes
(pg_ctl, Windows services) where "data or error" sentinels are a poor fit:
ensure_running() returns None, connect() returns a connection object, and
failures are almost always fatal — callers have no graceful degradation path.
Exceptions with full stack traces aid post-mortem diagnosis.
"""

import logging
import os
import shlex
import subprocess
import time
from pathlib import Path
from typing import Any

from contextlib import contextmanager

import psycopg2
from psycopg2 import pool, sql
from psycopg2.extras import register_composite as _register_composite

_CFG_PATH = Path(__file__).parent.parent.parent / "config" / "pg_config.toml"
_SERVICE_NAME = "postgresql-x64-18"
_DEFAULT_DATA_DIR = Path("D:/app/postgresql/data")
_LOGGER = None
_pool = None


def _get_logger():
    """Lazy-init logger → logs/infra/pg.log. Separate from pipeline logging."""
    global _LOGGER
    if _LOGGER is not None:
        return _LOGGER
    log_path = Path(__file__).parent.parent.parent / "logs" / "infra" / "pg.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    _LOGGER = logging.getLogger("infra.pg")
    _LOGGER.setLevel(logging.DEBUG)
    fh = logging.FileHandler(str(log_path), encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    _LOGGER.addHandler(fh)
    return _LOGGER


def _load_config() -> dict[str, Any]:
    if not _CFG_PATH.exists():
        raise RuntimeError(f"pg config not found: {_CFG_PATH}")

    import tomllib
    with _CFG_PATH.open("rb") as f:
        cfg = tomllib.load(f)

    required = ("host", "port", "dbname", "user", "password")
    for key in required:
        if key not in cfg:
            raise RuntimeError(f"pg_config.toml missing required field: {key}")
    return cfg


def _detect_data_dir(cfg: dict[str, Any]) -> Path:
    if "data_dir" in cfg:
        return Path(cfg["data_dir"])

    try:
        result = subprocess.run(
            ["sc", "qc", _SERVICE_NAME],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10
        )
        for line in result.stdout.splitlines():
            if "BINARY_PATH_NAME" in line:
                # Extract -D "path" from binary path
                parts = shlex.split(line)
                for i, p in enumerate(parts):
                    if p == "-D" and i + 1 < len(parts):
                        return Path(parts[i + 1])
    except Exception as e:
        _get_logger().warning("sc qc query failed, cannot detect PG data dir: %s", e)

    if _DEFAULT_DATA_DIR.exists():
        return _DEFAULT_DATA_DIR

    raise RuntimeError("cannot determine postgres data_dir")


def _startup_was_recovery(data_dir: Path) -> bool | None:
    """Check whether the most recent PG startup involved crash recovery.

    Reads the latest PG log file; returns None if the log cannot be read.
    """
    log_dir = data_dir / "log"
    if not log_dir.is_dir():
        return None
    log_files = sorted(log_dir.glob("postgresql-*.log"))
    if not log_files:
        return None
    # PG on Chinese Windows writes logs in GBK; fall back to UTF-8
    raw = log_files[-1].read_bytes()
    for enc in ("gbk", "utf-8"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        return None
    # Find the last startup line, then scan forward for recovery markers
    startup_markers = ["starting PostgreSQL ", "正在启动 PostgreSQL "]
    recovery_markers = [
        "was not properly shut down",
        "没有正确的关闭",
        "starting archive recovery",
        "自动恢复状态",
        "redo starts",
        "invalid record length",
        "数据库系统中断",
    ]
    last_startup = -1
    for m in startup_markers:
        pos = text.rfind(m)
        if pos > last_startup:
            last_startup = pos
    if last_startup == -1:
        return None
    tail = text[last_startup:]
    for m in recovery_markers:
        if m in tail:
            return True
    return False


def _read_pid(data_dir: Path) -> int | None:
    pid_file = data_dir / "postmaster.pid"
    if not pid_file.exists():
        return None
    try:
        first_line = pid_file.read_text(encoding="utf-8").splitlines()[0].strip()
        return int(first_line)
    except (ValueError, OSError, IndexError):
        return None


def _pid_is_alive(pid: int) -> bool:
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5
        )
        return str(pid) in result.stdout
    except Exception as e:
        _get_logger().warning("tasklist check failed for pid=%s: %s", pid, e)
        return False


def _connect(cfg: dict[str, Any], connect_timeout: int = 3) -> Any:
    return psycopg2.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["dbname"],
        user=cfg["user"],
        password=cfg["password"],
        connect_timeout=connect_timeout,
    )


def connect() -> Any:
    cfg = _load_config()
    return _connect(cfg)


# ── 连接池 ───────────────────────────────────────────────────


def init_pool(minconn: int = 2, maxconn: int = 5) -> None:
    """启动时调用一次，创建全局连接池。"""
    global _pool
    if _pool is not None:
        return
    cfg = _load_config()
    _pool = pool.ThreadedConnectionPool(
        minconn=minconn,
        maxconn=maxconn,
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["dbname"],
        user=cfg["user"],
        password=cfg["password"],
        connect_timeout=3,
    )


@contextmanager
def pool_connection():
    """从池借连接，用完后 rollback + 归还。"""
    if _pool is None:
        raise RuntimeError("pool not initialized — call init_pool() at startup")
    conn = _pool.getconn()
    try:
        yield conn
    finally:
        conn.rollback()
        _pool.putconn(conn)


def register_types(conn: Any) -> type | None:
    """Register schema-specific composite types with psycopg2 (idempotent).

    Currently only ``locale_text``. Call after ``connect()``; skip
    when connecting to a different schema that lacks the type.

    Returns the namedtuple class for ``locale_text`` so callers can
    construct composite values for INSERT (e.g. ``LocaleText(enUS=..., deDE=..., ...)``).
    """
    caster = _register_composite("locale_text", conn, globally=True)
    return caster.type


def get_pg_connection() -> Any:
    return connect()


def is_running() -> bool:
    try:
        cfg = _load_config()
        conn = _connect(cfg, connect_timeout=3)
        conn.close()
        return True
    except (psycopg2.OperationalError, psycopg2.Error, OSError):
        return False
    except Exception as e:
        _get_logger().warning("is_running check failed unexpectedly: %s", e)
        return False


def cleanup_stale_pid(data_dir: Path, logger: logging.Logger) -> bool:
    pid = _read_pid(data_dir)
    if pid is None:
        return False
    if not _pid_is_alive(pid):
        pid_file = data_dir / "postmaster.pid"
        pid_file.unlink()
        logger.info(f"cleaned up stale postmaster.pid (PID {pid} not alive)")
        return True
    return False


def kill_stuck_postgres(data_dir: Path, logger: logging.Logger) -> None:
    pid = _read_pid(data_dir)
    if pid is None:
        return
    if not _pid_is_alive(pid):
        return
    if is_running():
        return
    subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, encoding="utf-8", errors="replace", timeout=10)
    for _ in range(30):
        if not _pid_is_alive(pid):
            break
        time.sleep(1)
    pid_file = data_dir / "postmaster.pid"
    if pid_file.exists():
        pid_file.unlink()
        logger.info(f"removed postmaster.pid after killing stuck PID {pid}")


def ensure_running(logger: logging.Logger) -> None:
    if is_running():
        return

    cfg = _load_config()
    data_dir = _detect_data_dir(cfg)
    logger.info(f"data_dir: {data_dir}")

    cleanup_stale_pid(data_dir, logger)

    pid = _read_pid(data_dir)
    if pid is not None and _pid_is_alive(pid):
        raise RuntimeError(
            f"PostgreSQL PID {pid} is alive but not accepting connections. "
            f"It may be stuck during startup/recovery. "
            f"Manual check: pg_ctl status -D \"{data_dir}\". "
            f"Force kill: taskkill /PID {pid} /F"
        )

    # Spawn PG with minimal env to avoid venv DLL leaks (STATUS_DLL_INIT_FAILED)
    clean_env = {"SystemRoot": os.environ["SystemRoot"], "PATH": os.environ.get("PATH", "")}

    # Try pg_ctl start
    pg_ctl = data_dir.parent / "bin" / "pg_ctl.exe"
    started = False
    if pg_ctl.exists():
        try:
            subprocess.run(
                [str(pg_ctl), "start", "-D", str(data_dir), "-w", "-t", "30"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=35, env=clean_env
            )
            started = True
        except subprocess.TimeoutExpired:
            logger.warning("pg_ctl start timed out")
        except Exception as e:
            logger.warning(f"pg_ctl start failed: {e}")

    # Fallback: Windows service
    if not started:
        try:
            subprocess.run(
                ["net", "start", _SERVICE_NAME],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=30, env=clean_env
            )
        except subprocess.TimeoutExpired:
            pass
        except Exception:
            pass

    # Wait for ready
    for _ in range(30):
        if is_running():
            logger.info("PostgreSQL is ready")
            return
        time.sleep(1)

    raise RuntimeError(
        f"PostgreSQL did not become ready after 30s. "
        f"Check: pg_ctl status -D \"{data_dir}\""
    )


def get_pg_connection_with_retry(logger: logging.Logger) -> Any:
    ensure_running(logger)
    return get_pg_connection()


# ── 完整性校验 ─────────────────────────────────────────────

def _discover_user_tables(cur) -> list[str]:
    """Discover all user tables and materialized views in the ``public`` schema.

    Partition children are excluded — scanning the parent partitioned table
    routes to all child partitions, so scanning them individually would be
    redundant I/O (320 extra full scans for card_asset_data alone).
    """
    cur.execute("""
        SELECT relname FROM pg_class c
        WHERE c.relnamespace = 'public'::regnamespace
          AND c.relkind IN ('r', 'p')
          AND NOT c.relispartition
        UNION
        SELECT matviewname FROM pg_catalog.pg_matviews
        WHERE schemaname = 'public'
        ORDER BY 1
    """)
    return [row[0] for row in cur.fetchall()]


def verify_integrity(logger: logging.Logger | None = None) -> dict[str, str]:
    """Full-scan every user table / materialized view in ``public``, relying on
    data_checksums to catch page-level corruption.  Then verify every B-tree
    index via ``amcheck`` and auto-REINDEX any that fail.  Returns
    ``{table_or_index_name: "ok" | error_message}``.
    """
    if logger is None:
        logger = logging.getLogger("pg_verify")
    results: dict[str, str] = {}
    try:
        conn = connect()
    except Exception as e:
        msg = f"failed to connect: {e}"
        logger.info(f"[pg verify] {msg}")
        return {"_connect": msg}
    conn.autocommit = True
    try:
        cur = conn.cursor()
        tables = _discover_user_tables(cur)
        for table in tables:
            try:
                cur.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table)))
                cur.fetchone()
                results[table] = "ok"
                logger.info(f"[pg verify] {table}: ok")
            except Exception as e:
                results[table] = str(e).rstrip("\n")
                logger.info(f"[pg verify] {table}: CORRUPT — {e}")

        # ── Index integrity via amcheck ──
        _verify_indexes(cur, results, logger)
    finally:
        conn.close()
    return results


def _discover_indexes(cur) -> list[tuple[str, str, list[str]]]:
    """Return [(idx_name, table_name, [col_names]), ...] for all public btree indexes.

    Partition parent indexes (relkind='p') are excluded — they are ON ONLY
    with no physical pages, so amcheck cannot verify them. Individual
    partition indexes hold the actual data and are verified instead.
    """
    cur.execute("""
        SELECT c.relname AS idx_name, t.relname AS table_name,
               array_agg(a.attname ORDER BY array_position(i.indkey, a.attnum)) AS cols
        FROM pg_index i
        JOIN pg_class c ON c.oid = i.indexrelid
        JOIN pg_class t ON t.oid = i.indrelid
        JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
        JOIN pg_am am ON am.oid = c.relam
        WHERE am.amname = 'btree'
          AND t.relnamespace = 'public'::regnamespace
          AND t.relkind != 'p'
        GROUP BY c.relname, t.relname, i.indkey
    """)
    return [(r[0], r[1], r[2]) for r in cur.fetchall()]


def _try_superuser_connect(logger: logging.Logger) -> Any | None:
    """Connect as superuser using PG_SU_USER / PG_SU_PASSWORD env vars, if set."""
    su_user = os.environ.get("PG_SU_USER", "").strip()
    su_pass = os.environ.get("PG_SU_PASSWORD", "").strip()
    if not su_user or not su_pass:
        return None

    cfg = _load_config()
    try:
        conn = psycopg2.connect(
            host=cfg["host"], port=cfg["port"], dbname=cfg["dbname"],
            user=su_user, password=su_pass,
        )
        conn.autocommit = True
        logger.info(f"[pg verify] superuser connected as {su_user}")
        return conn
    except Exception as e:
        logger.info(f"[pg verify] superuser connect failed: {e}")
        return None


def _condense_partition_results(
    per_table: dict[str, tuple[int, int]], logger: logging.Logger
) -> None:
    """Log condensed index results: partition children merged under parent table."""
    import re
    parent_counts: dict[str, tuple[int, int]] = {}
    standalone: dict[str, tuple[int, int]] = {}

    for table_name, (ok, failed) in sorted(per_table.items()):
        m = re.match(r"^(.+)_v\d+$", table_name)
        if m:
            parent = m.group(1)
            po, pf = parent_counts.get(parent, (0, 0))
            parent_counts[parent] = (po + ok, pf + failed)
        else:
            standalone[table_name] = (ok, failed)

    for table_name, (ok, failed) in standalone.items():
        status = f"{ok} index{'es' if ok > 1 else ''} ok"
        if failed:
            status += f", {failed} failed"
        logger.info(f"[pg verify] {table_name}: {status}")

    for parent, (ok, failed) in sorted(parent_counts.items()):
        status = f"{ok} partition indexes ok"
        if failed:
            status += f", {failed} failed"
        logger.info(f"[pg verify] {parent}: {status}")


def _verify_indexes_amcheck(cur, indexes, results, logger):
    """Verify indexes via bt_index_check (requires superuser)."""
    from collections import defaultdict
    groups: dict[str, list[str]] = defaultdict(list)
    for idx_name, table_name, _cols in indexes:
        groups[table_name].append(idx_name)
    per_table: dict[str, tuple[int, int]] = {}
    for table_name, idx_list in sorted(groups.items()):
        ok, failed = 0, 0
        for idx_name in idx_list:
            try:
                cur.execute(sql.SQL("SELECT bt_index_check({}::regclass)").format(sql.Literal(idx_name)))
                ok += 1
            except Exception as e:
                failed += 1
                msg = str(e).rstrip("\n")
                logger.info(f"[pg verify] index {idx_name}: CORRUPT — {msg}")
                try:
                    cur.execute(f"REINDEX INDEX \"{idx_name}\"")
                    results[f"idx:{idx_name}"] = f"repaired: {msg}"
                    logger.info(f"[pg verify] index {idx_name}: REINDEX complete")
                except Exception as e2:
                    results[f"idx:{idx_name}"] = f"repair failed: {e2}"
                    logger.info(f"[pg verify] index {idx_name}: REINDEX failed — {e2}")
        per_table[table_name] = (ok, failed)
    _condense_partition_results(per_table, logger)


def _verify_indexes_seqscan(cur, indexes, results, logger):
    """Verify indexes by probing each column set with seqscan disabled."""
    from collections import defaultdict
    groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for idx_name, table_name, cols in indexes:
        groups[table_name].append((idx_name, " AND ".join(f"\"{c}\" IS NOT NULL" for c in cols)))
    cur.execute("SET enable_seqscan = OFF")
    per_table: dict[str, tuple[int, int]] = {}
    for table_name, idx_list in sorted(groups.items()):
        ok, failed = 0, 0
        for idx_name, conditions in idx_list:
            try:
                cur.execute(sql.SQL("SELECT 1 FROM {} WHERE {} LIMIT 1").format(sql.Identifier(table_name), sql.SQL(conditions)))
                cur.fetchone()
                ok += 1
            except Exception as e:
                failed += 1
                msg = str(e).rstrip("\n")
                logger.info(f"[pg verify] index {idx_name}: CORRUPT — {msg}")
                try:
                    cur.execute(f"REINDEX INDEX \"{idx_name}\"")
                    results[f"idx:{idx_name}"] = f"repaired: {msg}"
                    logger.info(f"[pg verify] index {idx_name}: REINDEX complete")
                except Exception as e2:
                    results[f"idx:{idx_name}"] = f"repair failed: {e2}"
                    logger.info(f"[pg verify] index {idx_name}: REINDEX failed — {e2}")
        per_table[table_name] = (ok, failed)
    _condense_partition_results(per_table, logger)
    cur.execute("SET enable_seqscan = ON")


def _verify_indexes(cur, results: dict[str, str], logger: logging.Logger) -> None:
    """Verify every user btree index; auto-REINDEX on failure.

    Tries superuser + bt_index_check() first (prompts on stdin), falls back
    to probing with seqscan disabled.
    """
    indexes = _discover_indexes(cur)
    if not indexes:
        logger.info("[pg verify] no btree indexes found")
        return

    su_conn = _try_superuser_connect(logger)
    if su_conn is not None:
        try:
            su_cur = su_conn.cursor()
            _verify_indexes_amcheck(su_cur, indexes, results, logger)
            return
        finally:
            su_conn.close()

    _verify_indexes_seqscan(cur, indexes, results, logger)


def diagnose(logger: logging.Logger | None = None, full: bool = False) -> None:
    if logger is None:
        logger = logging.getLogger("pg_diagnose")

    try:
        cfg = _load_config()
    except RuntimeError as e:
        logger.info(f"[pg diagnose] config error: {e}")
        return

    data_dir = _detect_data_dir(cfg)
    logger.info(f"[pg diagnose] data_dir: {data_dir}")
    logger.info(f"[pg diagnose] host={cfg['host']} port={cfg['port']} dbname={cfg['dbname']}")

    running = is_running()
    logger.info(f"[pg diagnose] accepting connections: {running}")

    pid = _read_pid(data_dir)
    if pid is not None:
        alive = _pid_is_alive(pid)
        logger.info(f"[pg diagnose] postmaster.pid PID={pid}, alive={alive}")
        if alive and not running:
            logger.info("[pg diagnose] ISSUE: PID alive but not accepting — may be stuck during startup/recovery")
    else:
        logger.info("[pg diagnose] no postmaster.pid")

    if full:
        logger.info("[pg diagnose] full integrity scan...")
        results = verify_integrity(logger)
        corrupt = [t for t, s in results.items() if s != "ok"]
        if corrupt:
            logger.info(f"[pg diagnose] INTEGRITY FAIL: {len(corrupt)} table(s) corrupt — {corrupt}")
        else:
            logger.info("[pg diagnose] integrity: all tables ok")
    else:
        was_recovery = _startup_was_recovery(data_dir)
        if was_recovery:
            logger.info("[pg diagnose] last startup was crash recovery — consider diagnose(full=True)")
        elif was_recovery is None:
            logger.info("[pg diagnose] cannot determine whether last startup was crash recovery")


# ── pipeline_meta helpers ──────────────────────────────────────────────────

DDL_PIPELINE_META = """
    CREATE TABLE IF NOT EXISTS pipeline_meta (
        table_name   TEXT PRIMARY KEY,
        version_name TEXT NOT NULL,
        core_hash    TEXT NOT NULL,
        refreshed_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
"""


def ensure_pipeline_meta(conn):
    """Create pipeline_meta table if it doesn't exist."""
    with conn.cursor() as cur:
        cur.execute(DDL_PIPELINE_META)
    conn.commit()


def pipeline_meta_is_fresh(conn, table_name, version_name, core_hash) -> bool:
    """Check if pipeline_meta is up to date for the given table. Returns True to skip."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT version_name, core_hash FROM pipeline_meta WHERE table_name = %s",
            (table_name,),
        )
        row = cur.fetchone()
    if row is None:
        return False
    meta_version, meta_hash = row
    return meta_version == version_name and meta_hash == core_hash


def upsert_pipeline_meta(conn, table_name, version_name, core_hash):
    """Insert or update pipeline_meta for the given table."""
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at) "
            "VALUES (%s, %s, %s, now()) "
            "ON CONFLICT (table_name) DO UPDATE SET "
            "    version_name = EXCLUDED.version_name, "
            "    core_hash = EXCLUDED.core_hash, "
            "    refreshed_at = now()",
            (table_name, version_name, core_hash),
        )
    conn.commit()
