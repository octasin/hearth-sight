"""sql/schema 镜像对账 / 生成 CLI（W3 ⑨；核心逻辑在 src/infra/schema_mirror.py）。

用法：
    uv run python scripts/verify_schema.py          # 对账（默认；schema 变更时手动跑）
    uv run python scripts/verify_schema.py --sync   # 从活库（再）生成镜像文件

不进 verify_repo 提交门禁——PG 依赖不阻断提交；管线侧的机械维持见
card_asset_data step 的 precheck/sync_after_ddl 挂钩。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.infra.pg import connect
from src.infra import schema_mirror


def main() -> int:
    sync_mode = "--sync" in sys.argv[1:]
    conn = connect()
    try:
        if sync_mode:
            files = schema_mirror.sync(conn)
            print(f"已生成 {len(files)} 个镜像文件:")
            for f in files:
                print(f"    {f}")
            return 0
        problems = schema_mirror.run(conn)
        for p in problems:
            print(f"FAIL {p}")
        print(f"{'通过' if not problems else '失败'}: {len(problems)} 个违规")
        return 1 if problems else 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
