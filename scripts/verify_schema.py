"""sql/schema 镜像 DDL 对账 + --sync 生成；sql/types 复合类型对账（W3 ⑨）。

镜像契约（sql/README.md）：**文件 ⊆ 库**——镜像列必须存在于活库；库中多出的列仅对
声明 `-- dynamic-columns` 的表（动态 DDL，如 card_asset_data）合法漂移，其余表即违规；
活库逻辑表无镜像同样违规（逼镜像覆盖完整）。分区子表（*_vNNN）不参与。

对账比列**存在性**与复合类型**属性集**，不比类型细节——镜像由 --sync 从活库生成，
类型漂移通过再次 --sync 的 git diff 显现，属评审范畴。不进 verify_repo 提交门禁
（PG 依赖不阻断提交；schema 变更时手动跑）。

用法：
    uv run python scripts/verify_schema.py          # 对账（默认）
    uv run python scripts/verify_schema.py --sync   # 从活库（再）生成镜像文件
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.infra.pg import connect

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "sql" / "schema"
TYPES_DIR = ROOT / "sql" / "types"

# 动态 DDL 表：管线按 CARD asset 字段自动增列，库多列视为合法漂移
DYNAMIC_COLUMNS_TABLES = {"card_asset_data"}

_MIRROR_HEADER = "-- mirror: 对账基准，勿直接执行\n"
_SPEC_LINK = "语义见 docs/specs/schema/pg/{table}.md（为什么/读写方）\n"

_SKIP_LINE = re.compile(r"^\s*(PRIMARY KEY|FOREIGN KEY|UNIQUE|CHECK|CONSTRAINT|EXCLUDE)\b", re.I)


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


# ── 入口 ───────────────────────────────────────────────────────────────────

def sync(conn) -> list[str]:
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


def run(conn) -> list[str]:
    mirrors = {}
    for path in sorted(SCHEMA_DIR.glob("*.sql")):
        name, cols = parse_table_mirror(path.read_text(encoding="utf-8"))
        mirrors[name] = cols
    types_mirrors = {}
    for path in sorted(TYPES_DIR.glob("*.sql")):
        name, attrs = parse_type_mirror(path.read_text(encoding="utf-8"))
        types_mirrors[name] = attrs
    return verify_mirrors(mirrors, types_mirrors,
                          fetch_tables(conn), fetch_composite_types(conn))


def main() -> int:
    sync_mode = "--sync" in sys.argv[1:]
    conn = connect()
    try:
        if sync_mode:
            files = sync(conn)
            print(f"已生成 {len(files)} 个镜像文件:")
            for f in files:
                print(f"    {f}")
            return 0
        problems = run(conn)
        for p in problems:
            print(f"FAIL {p}")
        print(f"{'通过' if not problems else '失败'}: {len(problems)} 个违规")
        return 1 if problems else 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
