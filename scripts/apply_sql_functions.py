"""sql/functions/ 部署脚本——dry-run 默认，--apply 显式部署。

dry-run 语义：每个文件在事务内试执行，比较 pg_get_functiondef 规范形的前后差异，
然后回滚（零副作用）。裸文本比较不可用：pg_get_functiondef 会规范化签名/分隔符/子句
布局，源文件与库内定义即使语义相同也字节不同。

用法：
    uv run python scripts/apply_sql_functions.py            # dry-run，只报告
    uv run python scripts/apply_sql_functions.py --apply    # 部署非 current 的文件
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg2

from src.infra.pg import connect

SQL_DIR = Path(__file__).resolve().parent.parent / "sql" / "functions"

_FN_RE = re.compile(
    r"CREATE\s+OR\s+REPLACE\s+FUNCTION\s+([A-Za-z_][\w.]*)\s*\(", re.IGNORECASE)


def parse_function_name(sql_text: str) -> str:
    m = _FN_RE.search(sql_text)
    if not m:
        raise ValueError("文件中未找到 CREATE OR REPLACE FUNCTION")
    return m.group(1).split(".")[-1]  # 去 schema 限定，proname 查询用


def current_defs(cur, name: str) -> list[tuple[str, str]]:
    """库内该 proname 全部重载的 (签名, 规范形定义)。"""
    cur.execute(
        "SELECT oid::regprocedure::text, pg_get_functiondef(oid) "
        "FROM pg_proc WHERE proname = %s ORDER BY 1",
        (name,),
    )
    return cur.fetchall()


def classify(cur, path: Path) -> str:
    """在当前事务内试执行并分类，返回 CURRENT / UPDATE / CREATE。调用方决定回滚或提交。"""
    sql = path.read_text(encoding="utf-8")
    name = parse_function_name(sql)
    before = current_defs(cur, name)
    cur.execute(sql)
    after = current_defs(cur, name)
    if not before:
        return "CREATE"
    return "CURRENT" if before == after else "UPDATE"


def main() -> int:
    apply_mode = "--apply" in sys.argv[1:]
    conn = connect()
    statuses: dict[str, list[str]] = {"CURRENT": [], "UPDATE": [], "CREATE": []}

    try:
        for path in sorted(SQL_DIR.glob("*.sql")):
            try:
                conn.autocommit = False
                with conn.cursor() as cur:
                    status = classify(cur, path)
                if apply_mode and status != "CURRENT":
                    conn.commit()
                else:
                    conn.rollback()
                statuses[status].append(path.name)
            except (psycopg2.Error, ValueError) as e:
                conn.rollback()
                print(f"ERROR {path.name}: {e}")
                statuses.setdefault("ERROR", []).append(path.name)
    finally:
        conn.close()

    verb = "applied" if apply_mode else "would change"
    for status in ("CREATE", "UPDATE", "CURRENT", "ERROR"):
        files = statuses.get(status, [])
        if not files:
            continue
        label = {"CREATE": f"absent in PG ({verb})",
                 "UPDATE": f"differs from PG ({verb})",
                 "CURRENT": "already current",
                 "ERROR": "failed to classify"}[status]
        print(f"[{status}] {label}: {len(files)}")
        for f in files:
            print(f"    {f}")
    return 1 if statuses.get("ERROR") else 0


if __name__ == "__main__":
    sys.exit(main())
