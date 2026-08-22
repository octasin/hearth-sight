"""card_tag 物化列一致性对账——value/ref_value 列 vs 真值表函数直算。

用法：
    uv run python scripts/verify_card_tag_consistency.py   # 全版本对账

原理：翻译是 (origin_value, is_power_keyword, is_reference) 的纯函数，
故 SELECT DISTINCT 五列的组合集很小；每个组合经
src/infra/tag_values.compute_tag_values 直算比对——组合集全覆盖即全表
3200 万行全覆盖。违规 > 0 时按版本报数。

不进 verify_repo 提交门禁（PG 依赖，同 verify_schema 家族）；运行时机：
管线跑后 / 真值表函数变更后。函数变更=新旧版本算法分界，历史列不重算
——届时本脚本按分界版本化（分界前版本对旧规则核验），分界裁决随
decision（architecture/2026-08-23-tag-value-single-read-point）。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.infra.pg import connect
from src.infra.tag_values import compute_tag_values


def main() -> int:
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT DISTINCT version_id, origin_value, is_power_keyword,
                          is_reference, value, ref_value
                   FROM card_tag"""
            )
            combos = cur.fetchall()
        mismatches: dict[int, int] = {}
        for version_id, origin, is_pk, is_ref, value, ref_value in combos:
            expected = compute_tag_values(origin, is_pk, is_ref)
            if (value, ref_value) != expected:
                mismatches[version_id] = mismatches.get(version_id, 0) + 1
        print(f"组合集: {len(combos)} 组（DISTINCT 五列，覆盖全部行）")
        for version_id in sorted(mismatches):
            print(f"FAIL version {version_id}: {mismatches[version_id]} 个组合不符真值表")
        print(f"{'通过' if not mismatches else '失败'}: {len(mismatches)} 个版本违规")
        return 1 if mismatches else 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
