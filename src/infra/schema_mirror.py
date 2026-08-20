"""sql/schema 镜像核心——渲染/解析/对账/生成（W3 ⑨；管线挂钩见 card_asset_data step）。

镜像契约（sql/README.md）：**文件 ⊆ 库**；信任模型 = 变更者负责维持（对账为 tripwire），
不承诺"随时可信的当前态"——镜像的不可替代价值是 git 化的 schema 历史（diff/考古）。
"""

from __future__ import annotations

import re

from src.infra.paths import paths

ROOT = paths.root()
SCHEMA_DIR = ROOT / "sql" / "schema"
TYPES_DIR = ROOT / "sql" / "types"

# 动态 DDL 表：管线按 CARD asset 字段自动增列，库多列视为合法漂移
DYNAMIC_COLUMNS_TABLES = {"card_asset_data"}

_MIRROR_HEADER = "-- mirror: 对账基准，勿直接执行\n"
_SPEC_LINK = "语义见 docs/specs/schema/pg/{table}.md（为什么/读写方）\n"

_SKIP_LINE = re.compile(
    r"^\s*(PRIMARY KEY|FOREIGN KEY|UNIQUE|CHECK|CONSTRAINT|EXCLUDE)\b", re.I)


# ── 活库读取 ────────────────────────────────────────────────────────────────

def fetch_tables(conn) -> dict[str, dict]:
    """逻辑表（relkind r/p，排除 _vNNN 分区子表）→ {columns: [...], partitioned: bool}。"""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT c.relname, c.relkind = 'p' AS partitioned,
                   a.attname, format_type(a.atttypid, a.atttypmod) AS coltype,
                   NOT a.attnotnull AS nullable,
                   pg_get_expr(ad.adbin, ad.adrelid) AS coldefault
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            LEFT JOIN pg_attribute a
                  ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
            LEFT JOIN pg_attrdef ad ON ad.adrelid = c.oid AND ad.adnum = a.attnum
            WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
              AND c.relname !~ '_v[0-9]+$'
            ORDER BY c.relname, a.attnum
        """)
        tables: dict[str, dict] = {}
        for name, partitioned, col, coltype, nullable, coldefault in cur.fetchall():
            entry = tables.setdefault(
                name, {"columns": [], "partitioned": partitioned})
            entry["columns"].append({
                "name": col, "type": coltype or "",
                "nullable": nullable, "default": coldefault,
            })
        return tables


def fetch_constraints(conn) -> dict[str, dict]:
    """表 → {pk: [cols], fks: [(cols, ref_table)]}。"""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT tc.table_name, tc.constraint_type,
                   kcu.column_name, ccu.table_name AS ref_table
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
                 ON kcu.constraint_name = tc.constraint_name
                AND kcu.table_schema = tc.table_schema
            LEFT JOIN information_schema.constraint_column_usage ccu
                 ON ccu.constraint_name = tc.constraint_name
                AND ccu.table_schema = tc.table_schema
            WHERE tc.table_schema = 'public'
              AND tc.constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY')
            ORDER BY tc.table_name, tc.constraint_name, kcu.ordinal_position
        """)
        result: dict[str, dict] = {}
        for table, ctype, column, ref in cur.fetchall():
            entry = result.setdefault(table, {"pk": [], "fks": []})
            if ctype == "PRIMARY KEY" and column not in entry["pk"]:
                entry["pk"].append(column)
            elif ctype == "FOREIGN KEY":
                pair = (column, ref)
                if pair not in entry["fks"]:
                    entry["fks"].append(pair)
        return result


def fetch_composite_types(conn) -> dict[str, list[tuple[str, str]]]:
    """复合类型 → 有序 (属性名, 类型)。"""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT t.typname, a.attname, format_type(a.atttypid, a.atttypmod)
            FROM pg_type t
            JOIN pg_class c ON c.oid = t.typrelid AND c.relkind = 'c'
            JOIN pg_attribute a ON a.attrelid = c.oid
                 AND a.attnum > 0 AND NOT a.attisdropped
            ORDER BY t.typname, a.attnum
        """)
        types: dict[str, list[tuple[str, str]]] = {}
        for tname, attr, atype in cur.fetchall():
            types.setdefault(tname, []).append((attr, atype))
        return types


# ── 镜像渲染 / 解析（纯函数，可单测）────────────────────────────────────────

def render_table_mirror(name: str, columns: list[dict], constraints: dict,
                        partitioned: bool, dynamic: bool) -> str:
    lines = [_MIRROR_HEADER]
    if dynamic:
        lines.append("-- dynamic-columns: 管线动态增列，库中多出的列视为合法漂移\n")
    if partitioned:
        lines.append("-- 分区父表：子表 *_vNNN 不入镜像\n")
    lines.append("-- " + _SPEC_LINK.format(table=name))
    lines.append(f"CREATE TABLE {name} (")

    width = max((len(c["name"]) for c in columns), default=0)
    for col in columns:
        piece = f"    {col['name']:<{width}} {col['type']}"
        if not col["nullable"]:
            piece += " NOT NULL"
        if col["default"]:
            piece += f" DEFAULT {col['default']}"
        lines.append(piece + ",")

    pk = constraints.get("pk") or []
    if pk:
        lines.append("    PRIMARY KEY (" + ", ".join(pk) + "),")
    for column, ref in constraints.get("fks", []):
        lines.append(f"    FOREIGN KEY ({column}) REFERENCES {ref},")

    body = "\n".join(lines)
    return body.rstrip(",") + "\n);\n"


def parse_table_mirror(text: str) -> tuple[str, list[str]]:
    """从镜像文本取表名与列名序列（约束行跳过）。"""
    name_match = re.search(r"CREATE TABLE\s+(\w+)\s*\(", text)
    if not name_match:
        raise ValueError("镜像中未找到 CREATE TABLE")
    name = name_match.group(1)
    inner = text[name_match.end():text.rindex(");")]
    cols = []
    for line in inner.splitlines():
        stripped = line.strip()
        if not stripped or _SKIP_LINE.match(stripped):
            continue
        cols.append(stripped.split()[0].strip('"'))
    return name, cols


def render_type_mirror(name: str, attrs: list[tuple[str, str]]) -> str:
    lines = ["-- mirror: 复合类型唯一定义，勿直接执行\n",
             f"CREATE TYPE {name} AS ("]
    width = max((len(a) for a, _ in attrs), default=0)
    lines += [f'    "{a}"'.ljust(6 + width) + f" {t}," for a, t in attrs]
    return "\n".join(lines).rstrip(",") + "\n);\n"


def parse_type_mirror(text: str) -> tuple[str, list[tuple[str, str]]]:
    name_match = re.search(r"CREATE TYPE\s+(\w+)\s+AS\s*\(", text)
    if not name_match:
        raise ValueError("镜像中未找到 CREATE TYPE")
    name = name_match.group(1)
    inner = text[name_match.end():text.rindex(");")]
    attrs = []
    for line in inner.splitlines():
        stripped = line.strip().rstrip(",")
        if not stripped:
            continue
        attr, _, coltype = stripped.partition(" ")
        attrs.append((attr.strip('"'), coltype.strip()))
    return name, attrs


# ── 对账（纯函数）──────────────────────────────────────────────────────────

def verify_mirrors(mirrors: dict[str, list[str]], types_mirrors: dict,
                   live_tables: dict[str, dict],
                   live_types: dict[str, list[tuple[str, str]]]) -> list[str]:
    problems = []
    for name, cols in mirrors.items():
        if name not in live_tables:
            problems.append(f"{name}: 活库中不存在该表")
            continue
        live_cols = {c["name"] for c in live_tables[name]["columns"]}
        for col in cols:
            if col not in live_cols:
                problems.append(f"{name}.{col}: 镜像列不在活库（文件 ⊄ 库）")
        extra = live_cols - set(cols)
        if extra and name not in DYNAMIC_COLUMNS_TABLES:
            problems.append(
                f"{name}: 库多出列 {sorted(extra)}（未声明 dynamic-columns，属漂移）")
    for table in live_tables:
        if table not in mirrors:
            problems.append(f"{table}: 活库逻辑表无镜像")
    for name, attrs in types_mirrors.items():
        if name not in live_types:
            problems.append(f"{name}: 活库中不存在该复合类型")
        elif attrs != live_types[name]:
            problems.append(f"{name}: 复合类型属性集与活库不一致")
    return problems


# ── 加载 / 对账 / 生成 ──────────────────────────────────────────────────────

def load_mirrors() -> tuple[dict[str, list[str]], dict]:
    mirrors: dict[str, list[str]] = {}
    for path in sorted(SCHEMA_DIR.glob("*.sql")):
        name, cols = parse_table_mirror(path.read_text(encoding="utf-8"))
        mirrors[name] = cols
    types_mirrors: dict = {}
    for path in sorted(TYPES_DIR.glob("*.sql")):
        name, attrs = parse_type_mirror(path.read_text(encoding="utf-8"))
        types_mirrors[name] = attrs
    return mirrors, types_mirrors


def run(conn) -> list[str]:
    """全量对账，返回违规清单（CLI 与管线前置检查共用）。"""
    mirrors, types_mirrors = load_mirrors()
    return verify_mirrors(mirrors, types_mirrors,
                          fetch_tables(conn), fetch_composite_types(conn))


def sync(conn) -> list[str]:
    """从活库（再）生成镜像；只增改不删文件——已消失表的镜像留给手动对账报告处置。"""
    tables = fetch_tables(conn)
    constraints = fetch_constraints(conn)
    types = fetch_composite_types(conn)
    written = []
    SCHEMA_DIR.mkdir(parents=True, exist_ok=True)
    for name, entry in sorted(tables.items()):
        text = render_table_mirror(
            name, entry["columns"], constraints.get(name, {}),
            partitioned=entry["partitioned"],
            dynamic=name in DYNAMIC_COLUMNS_TABLES)
        (SCHEMA_DIR / f"{name}.sql").write_text(text, encoding="utf-8")
        written.append(f"sql/schema/{name}.sql")
    TYPES_DIR.mkdir(parents=True, exist_ok=True)
    for name, attrs in sorted(types.items()):
        (TYPES_DIR / f"{name}.sql").write_text(render_type_mirror(name, attrs),
                                               encoding="utf-8")
        written.append(f"sql/types/{name}.sql")
    return written


# ── 管线挂钩（card_asset_data step 调用；tracker 为 infra.logging.ErrorTracker）──

def precheck(conn, tracker) -> None:
    """管线运行前置对账：漂移即 fatal（廉价门禁前置——能脚本判的先于昂贵动作）。

    "活库中不存在该表"豁免：全新库 bootstrap 时后续 step 的表尚未建、
    step 顺序也会造成缺席，该类违规属手动对账（CLI）的职责。
    """
    drift = [p for p in run(conn) if "活库中不存在该表" not in p]
    if drift:
        detail = "\n  ".join(drift)
        tracker.fatal(
            f"sql/schema 镜像与活库漂移，拒绝运行（先处理再跑管线）:\n  {detail}\n"
            "处理：uv run python scripts/verify_schema.py --sync 并按 sql/README "
            "手动 DDL 规矩同提交入库（镜像 diff + 语义 spec + decision）",
            "card_asset_data 失败",
            f"schema 镜像漂移 {len(drift)} 项——先 --sync 并提交后再运行",
        )
    tracker.info("Schema mirror precheck OK — 镜像与活库对齐")


def sync_after_ddl(conn, tracker) -> None:
    """DDL 变更后刷新镜像——本次动态加列随版本运行的提交入库（git diff 即审计日志）。"""
    written = sync(conn)
    tracker.info(f"Schema mirrors refreshed ({len(written)} files) — "
                 "diff 即本次运行的 schema 变更审计")
