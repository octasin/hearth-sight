"""card_asset_data pipeline — read CARD records from dbf.unity3d, clean, expand into typed columns.

DDL is managed dynamically: CREATE TABLE on first run, ALTER TABLE ADD COLUMN
when new fields appear in a version update.  Fields removed from the CARD asset
are left in place (NULL for new versions).
"""

import psycopg2
from psycopg2.extras import execute_values

from src.infra.dbf import dbf
from src.infra.locale_text import LOCALES
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry, register_types
from src.infra import schema_mirror


def run():
    logger = setup_logger("card_asset_data")
    tracker = ErrorTracker(logger)

    conn = step_connect(tracker)
    # 镜像漂移 tripwire（W3 ⑨ 信任模型：变更者负责维持——本 step 是管线里唯一
    # 改列结构的写者，故前置对账在此把关全库漂移；详见 sql/README 与 decision）
    schema_mirror.precheck(conn, tracker)
    version_id = step_get_version(conn, tracker)
    step_check_complete(conn, version_id, tracker)

    event_map = step_load_event_map(tracker)
    cards = step_load_cards(event_map, tracker)

    LocaleText = step_ensure_ddl(conn, cards, tracker)
    # DDL 落定后刷新 sql/schema 镜像——diff 即本次运行动态加列的审计日志
    schema_mirror.sync_after_ddl(conn, tracker)

    set_map = step_parse_set_timing(event_map, tracker)
    step_write(conn, version_id, cards, set_map, LocaleText, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection ──────────────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}",
                       "card_asset_data 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("""
            DO $$ BEGIN
                CREATE TYPE locale_text AS (
                    "enUS" TEXT, "deDE" TEXT, "esES" TEXT, "esMX" TEXT,
                    "frFR" TEXT, "itIT" TEXT, "jaJP" TEXT, "koKR" TEXT,
                    "plPL" TEXT, "ptBR" TEXT, "ruRU" TEXT, "thTH" TEXT,
                    "zhCN" TEXT, "zhTW" TEXT
                );
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
        """)
    conn.commit()
    return conn


# ── Step 2: version lookup ─────────────────────────────────────────────────────

def step_get_version(conn, tracker):
    tracker.info("Looking up latest version...")
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if row is None:
            tracker.fatal(
                "No version row found — run version pipeline first",
                "card_asset_data 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id = row[0]
        tracker.info(f"version_id = {version_id}")
        return version_id


# ── Step 3: integrity check ────────────────────────────────────────────────────

def step_check_complete(conn, version_id, tracker):
    tracker.info("Checking if already imported...")
    with conn.cursor() as cur:
        cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables "
                    "WHERE table_name = 'card_asset_data')")
        if not cur.fetchone()[0]:
            return  # table doesn't exist yet — definitely not complete
        cur.execute("SELECT COUNT(*) FROM card_asset_data WHERE version_id = %s",
                    (version_id,))
        count = cur.fetchone()[0]
        if count > 0:
            # Also verify card_set is complete for this version
            cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables "
                        "WHERE table_name = 'card_set')")
            if cur.fetchone()[0]:
                cur.execute("SELECT COUNT(*) FROM card_set WHERE version_id = %s",
                            (version_id,))
                cs_count = cur.fetchone()[0]
                if cs_count > 0:
                    tracker.info(f"Already complete — {count} asset rows, {cs_count} set rows "
                                 f"for version_id={version_id}")
                    conn.close()
                    tracker.summary_and_exit()
                else:
                    tracker.warn(f"card_asset_data has {count} rows but card_set is empty "
                                 f"for version_id={version_id} — re-importing")
            else:
                tracker.info(f"Already complete — {count} rows for version_id={version_id}")
                conn.close()
                tracker.summary_and_exit()


# ── Step 4: EventMap ───────────────────────────────────────────────────────────

def step_load_event_map(tracker):
    tracker.info("Loading EventMap...")
    event_map = dbf.read_event_map()
    if dbf.is_error(event_map):
        tracker.fatal(
            f"EventMap: {dbf.error_message(event_map)}",
            "card_asset_data 失败",
            f"EventMap 加载失败: {dbf.error_message(event_map)}",
        )
    tracker.info(f"EventMap loaded — {len(event_map)} entries")
    return event_map


# ── Step 5: load & clean CARD records ───────────────────────────────────────────

def step_load_cards(event_map, tracker):
    tracker.info("Reading CARD records from dbf.unity3d...")
    records = dbf.read_records("CARD")
    if dbf.is_error(records):
        tracker.fatal(
            f"CARD: {dbf.error_message(records)}",
            "card_asset_data 失败",
            f"CARD asset 读取失败: {dbf.error_message(records)}",
        )

    tracker.info(f"Cleaning {len(records)} CARD records...")
    cards = []
    for rec in records:
        cleaned = _clean_card(rec, event_map, tracker)
        m_id = cleaned["m_ID"]
        cards.append((m_id, cleaned))

    tracker.info(f"Cleaned {len(cards)} cards")
    if not cards:
        tracker.fatal(
            "CARD asset 无数据 — 请检查 dbf.unity3d 是否完整",
            "card_asset_data 失败",
            "CARD asset 返回零行，dbf.unity3d 可能已损坏或版本不兼容",
        )
    return cards


def _clean_card(rec, event_map, tracker):
    """Clean a raw CARD record from dbf: expand locale fields, convert Event fields."""
    cleaned = {}
    for key, val in rec.items():
        if isinstance(val, dict) and "m_locValues" in val:
            loc_values = val["m_locValues"]
            if len(loc_values) != 14:
                tracker.fatal(
                    f"locale field '{key}' has {len(loc_values)} values (expected 14)",
                    "card_asset_data 失败",
                    f"字段 '{key}' 多语言数组长度异常: {len(loc_values)} ≠ 14",
                )
            cleaned[key] = dict(zip(LOCALES, loc_values))
        elif key.lower().endswith("event") and isinstance(val, int):
            name = event_map.get(val)
            if name is None:
                tracker.error(f"Event ID {val} not in EventMap (field '{key}') — stored as string")
                cleaned[key] = f"!UNKNOWN:{val}"
            else:
                cleaned[key] = name
        elif isinstance(val, bool):
            cleaned[key] = val
        else:
            cleaned[key] = val
    return cleaned


# ── Step 6: DDL management ─────────────────────────────────────────────────────

def step_ensure_ddl(conn, cards, tracker):
    """Infer column types, create or alter table, ensure indexes.
    Returns the LocaleText namedtuple class for use in INSERT.
    """
    tracker.info("Inferring column types from cleaned CARD records...")

    # 6.1 Infer types — sample up to 100 cards
    inferred = {}       # {pg_col_name: pg_type}
    null_fields = set()  # fields still null after sampling

    sample = cards[:100]
    # Use first card's field order (native CARD asset order from dbf)
    first_data = sample[0][1]
    ordered_keys = list(first_data.keys())

    for key in ordered_keys:
        pg_col = key.lower()
        pg_type = infer_field_type(key, sample, tracker)
        if pg_type is not None:
            inferred[pg_col] = pg_type
        else:
            null_fields.add(pg_col)
            inferred[pg_col] = "text"
            tracker.warn(f"Field '{key}' is NULL in all sampled cards — defaulting to text")

    # Post-inference: m_id must exist and be integer
    if "m_id" not in inferred:
        tracker.fatal(
            "CARD asset has no m_ID field — data source is corrupt",
            "card_asset_data 失败",
            "CARD asset 缺少 m_ID 字段，数据源异常",
        )
    if inferred["m_id"] != "integer":
        tracker.fatal(
            f"m_ID is not integer (inferred: {inferred['m_id']}) — format change",
            "card_asset_data 失败",
            f"m_ID 类型异常: 推断为 {inferred['m_id']}，期望 integer",
        )

    tracker.info(f"Inferred {len(inferred)} columns "
                 f"(locale_text: {sum(1 for v in inferred.values() if v == 'locale_text')}, "
                 f"integer: {sum(1 for v in inferred.values() if v == 'integer')}, "
                 f"text: {sum(1 for v in inferred.values() if v == 'text')})")

    # 6.2 CREATE TABLE or ALTER TABLE
    with conn.cursor() as cur:
        cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables "
                    "WHERE table_name = 'card_asset_data')")
        table_exists = cur.fetchone()[0]

    if not table_exists:
        _create_table(conn, inferred, tracker)
    else:
        _migrate_table(conn, inferred, tracker)

    # 6.3 Ensure card_set table
    _ensure_card_set(conn, tracker)

    # 6.4 Register locale_text composite for INSERT adaptation
    LocaleText = register_types(conn)

    # 6.5 Ensure indexes
    _ensure_indexes(conn, tracker)

    conn.commit()
    return LocaleText


def infer_field_type(key, sample, tracker):
    """Infer PG type for a CARD field by sampling rows.
    Returns None if all sampled values are NULL.
    """
    for _, data in sample:
        val = data.get(key)
        if val is None:
            continue
        if isinstance(val, dict):
            # Validate: all keys must be locale codes, and all 14 must be present
            if set(val.keys()) != set(LOCALES):
                tracker.fatal(
                    f"Field '{key}' is a dict but keys don't match LOCALES: {set(val.keys())}",
                    "card_asset_data 失败",
                    f"字段 '{key}' 的 locale 键不完整: {set(val.keys())}",
                )
            return "locale_text"
        if isinstance(val, bool):
            return "text"
        if isinstance(val, int):
            return "integer"
        if isinstance(val, str):
            return "text"
        tracker.fatal(
            f"Field '{key}' has unknown type: {type(val).__name__}",
            "card_asset_data 失败",
            f"字段 '{key}' 类型未知: {type(val).__name__}",
        )
    return None


def _create_table(conn, inferred, tracker):
    tracker.info("Creating card_asset_data table...")
    cols = ["version_id INTEGER NOT NULL"]
    for pg_col in inferred:
        cols.append(f"{pg_col} {inferred[pg_col]}")

    ddl = (
        "CREATE TABLE card_asset_data (\n    "
        + ",\n    ".join(cols)
        + ",\n    PRIMARY KEY (version_id, m_id)\n"
        + ") PARTITION BY LIST (version_id)"
    )
    with conn.cursor() as cur:
        cur.execute(ddl)
    tracker.info(f"Created card_asset_data with {len(cols)} columns")


def _migrate_table(conn, inferred, tracker):
    """Compare inferred types with existing PG columns, ADD COLUMN for new fields."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name, udt_name FROM information_schema.columns
            WHERE table_name = 'card_asset_data'
              AND column_name NOT IN ('version_id')
        """)
        existing = {row[0]: row[1] for row in cur.fetchall()}

    for pg_col in inferred:
        new_type = inferred[pg_col]
        if pg_col not in existing:
            tracker.info(f"ADD COLUMN {pg_col} {new_type}")
            with conn.cursor() as cur:
                cur.execute(f"ALTER TABLE card_asset_data ADD COLUMN {pg_col} {new_type}")
        elif normalize_pg_type(existing[pg_col]) != new_type.lower():
            tracker.fatal(
                f"Type change for '{pg_col}': PG={existing[pg_col]}, inferred={new_type}",
                "card_asset_data 失败",
                f"字段 '{pg_col}' 类型变更: PG={existing[pg_col]}, dbf={new_type}",
            )

    removed = set(existing) - set(inferred)
    for pg_col in sorted(removed):
        tracker.warn(f"Column '{pg_col}' removed from CARD asset — keeping in table")


def _ensure_indexes(conn, tracker):
    """Ensure trigram indexes for m_name column exist."""
    indexes = [
        ("idx_card_asset_data_name_zhcn_trgm",
         'CREATE INDEX IF NOT EXISTS idx_card_asset_data_name_zhcn_trgm '
         'ON card_asset_data USING gin (((m_name)."zhCN") gin_trgm_ops)'),
        ("idx_card_asset_data_name_enus_trgm",
         'CREATE INDEX IF NOT EXISTS idx_card_asset_data_name_enus_trgm '
         'ON card_asset_data USING gin (((m_name)."enUS") gin_trgm_ops)'),
    ]
    for idx_name, sql in indexes:
        try:
            with conn.cursor() as cur:
                cur.execute(sql)
        except psycopg2.Error as e:
            tracker.fatal(
                f"Failed to create index {idx_name}: {e}",
                "card_asset_data 失败",
                f"索引创建失败 {idx_name}: {e}",
            )


def _ensure_card_set(conn, tracker):
    """Create card_set table and set_id index if not exist."""
    with conn.cursor() as cur:
        cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables "
                    "WHERE table_name = 'card_set')")
        if not cur.fetchone()[0]:
            tracker.info("Creating card_set table...")
            cur.execute("""
                CREATE TABLE card_set (
                    version_id INTEGER NOT NULL,
                    dbf_id     INTEGER NOT NULL,
                    set_id     INTEGER,
                    PRIMARY KEY (version_id, dbf_id)
                ) PARTITION BY LIST (version_id)
            """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS card_set_set_id_idx
            ON card_set (set_id)
        """)


# ── Step 7: CARD_SET_TIMING ────────────────────────────────────────────────────

def step_parse_set_timing(event_map, tracker):
    """Parse CARD_SET_TIMING from dbf, return {m_cardId: set_id}.

    """

    tracker.info("Reading CARD_SET_TIMING...")
    records = dbf.read_records("CARD_SET_TIMING")
    if dbf.is_error(records):
        tracker.error(f"CARD_SET_TIMING: {dbf.error_message(records)} — all cards get set_id=NULL")
        return {}

    set_map = {}
    by_card = {}
    for rec in records:
        cid = rec["m_cardId"]
        eid = rec["m_eventTimingEvent"]
        sid = rec["m_cardSetId"]
        by_card.setdefault(cid, []).append((eid, sid))

    for cid, entries in by_card.items():
        set_map[cid] = resolve_set_id(cid, entries, event_map, tracker)

    tracker.info(f"CARD_SET_TIMING resolved — {len(set_map)} cards have set_id")
    return set_map


def resolve_set_id(card_id, entries, event_map, tracker):
    resolved = []
    for eid, sid in entries:
        name = event_map.get(eid)
        if name is None:
            tracker.error(f"CARD_SET_TIMING event ID {eid} not in EventMap (card_id={card_id})")
            continue
        resolved.append((name, sid))

    kept = []
    for name, sid in resolved:
        if name == "always":
            kept.append((name, sid))
        elif name.startswith("post_"):
            kept.append((name, sid))
        elif name.startswith("pre_"):
            continue  # discard silently
        else:
            tracker.error(f"CARD_SET_TIMING unknown event '{name}' (card_id={card_id}) — discarded")

    if not kept:
        if resolved:
            tracker.error(f"All CARD_SET_TIMING records discarded for card_id={card_id}")
        return None

    # always takes priority
    always_entries = [(n, s) for n, s in kept if n == "always"]
    if always_entries:
        return always_entries[0][1]

    # First post_*
    first = kept[0]
    post_sids = {s for n, s in kept if n.startswith("post_")}
    if len(post_sids) > 1:
        tracker.warn(
            f"CARD_SET_TIMING multiple post_* with different set_ids for card_id={card_id}: "
            f"using set_id={first[1]}"
        )
    return first[1]


# ── Step 8: assemble & write ───────────────────────────────────────────────────

def step_write(conn, version_id, cards, set_map, LocaleText, tracker):
    tracker.info("Assembling card_asset_data rows...")

    # Get column list from PG, exclude set_id (it's in card_set)
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name, ordinal_position FROM information_schema.columns
            WHERE table_name = 'card_asset_data' ORDER BY ordinal_position
        """)
        col_rows = cur.fetchall()

    # Deduplicate: partitioned tables return each column once per partition
    columns = list(dict.fromkeys(row[0] for row in col_rows if row[0] != "set_id"))
    if "version_id" in columns:
        columns.remove("version_id")
    columns = ["version_id"] + columns
    tracker.info(f"card_asset_data has {len(columns)} columns (set_id excluded)")

    # Build card_asset_data value tuples
    # 入口归一（decision 2026-08-23-cad-intake-normalization）：dbf 记录缺字段（取值
    # None）按列类型归一为空值——text→""、int→0、locale_text→全空。替换计数入
    # error（summary 露头不阻断，外部假设断裂信号见 notes/game-assumptions.md A4）；
    # v1–318 历史存量 NULL 不回溯。
    asset_tuples = []
    set_tuples = []
    substituted: dict[str, int] = {}
    for m_id, data in cards:
        row = []
        for col in columns:
            if col == "version_id":
                row.append(version_id)
            else:
                val = get_dbf_value(data, col)
                udt = _col_type(conn, col)
                if val is None:
                    substituted[col] = substituted.get(col, 0) + 1
                    row.append(_empty_default(udt))
                elif udt == "locale_text" and isinstance(val, dict):
                    row.append(tuple(val.get(loc, "") for loc in LOCALES))
                else:
                    row.append(val)
        asset_tuples.append(tuple(row))

        # card_set row
        sid = set_map.get(data.get("m_ID", m_id))
        set_tuples.append((version_id, m_id, sid))

    for col, n in sorted(substituted.items()):
        tracker.error(f"dbf 记录缺字段 {col} ×{n} —— 已按空值归一")

    tracker.info(f"Writing {len(asset_tuples)} card_asset_data rows + {len(set_tuples)} card_set rows...")

    # 两表两事务：一致性由提交后计数对账保证，不由事务原子性保证
    # （decision 2026-08-23-card-set-two-transactions）
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS card_asset_data_v{version_id} "
                f"PARTITION OF card_asset_data FOR VALUES IN ({version_id})"
            )
            sql = f"INSERT INTO card_asset_data ({', '.join(columns)}) VALUES %s"
            execute_values(cur, sql, asset_tuples)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS card_set_v{version_id} "
                f"PARTITION OF card_set FOR VALUES IN ({version_id})"
            )
            execute_values(
                cur,
                "INSERT INTO card_set (version_id, dbf_id, set_id) VALUES %s",
                set_tuples,
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    # 提交后对账：两表实存行数应各自等于构造行数（1:1 构造，传递即两表相等）。
    # 不等走 error——尾部 summary 以退出码 2 暴露，不炸管线（幂等自愈层重跑兜底）
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM card_asset_data WHERE version_id = %s", (version_id,))
        cad_count = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM card_set WHERE version_id = %s", (version_id,))
        set_count = cur.fetchone()[0]
    if (cad_count, set_count) != (len(asset_tuples), len(set_tuples)):
        tracker.error(
            f"post-write count mismatch v{version_id}: card_asset_data {cad_count} "
            f"(built {len(asset_tuples)}), card_set {set_count} (built {len(set_tuples)})"
        )

    tracker.info(f"Wrote {len(asset_tuples)} asset rows + {len(set_tuples)} set rows")


def get_dbf_value(data, pg_col):
    """Get value from cleaned CARD data dict by PG column name.
    PG column names are lowercased dbf field names (e.g. m_textinhand → m_textInHand).
    """
    for key, val in data.items():
        if key.lower() == pg_col:
            return val
    return None


def normalize_pg_type(udt_name):
    """Map PG udt_name to our canonical type names."""
    return {"int4": "integer", "int8": "integer", "float8": "text"}.get(udt_name, udt_name.lower())


def _empty_default(udt):
    """入口归一的空值：text→""、int→0、locale_text→全空 14 空串；未知类型保守 None。"""
    if udt == "locale_text":
        return tuple("" for _ in LOCALES)
    if udt in ("int2", "int4", "int8"):
        return 0
    if udt in ("text", "varchar"):
        return ""
    return None


def _col_type(conn, col):
    """Get PG udt_name for a column (cached per connection)."""
    if not hasattr(_col_type, "_cache"):
        _col_type._cache = {}
        with conn.cursor() as cur:
            cur.execute("""
                SELECT column_name, udt_name FROM information_schema.columns
                WHERE table_name = 'card_asset_data'
            """)
            for name, udt in cur.fetchall():
                _col_type._cache[name] = udt
    return _col_type._cache.get(col)
