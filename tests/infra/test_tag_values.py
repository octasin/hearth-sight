"""Tests for src/infra/tag_values.py — 真值表四组合全锁（转录保真度）。

规则的唯一合法改写理由：新版游戏反编译出 LoadTagFromDBF_SetTags 差异
（L1 出处 artifacts/full_cs/EntityDef.cs:327-345）——改这里必须同提交
走 decision 并附新证据。
"""

import pytest

from src.infra.tag_values import compute_tag_values


@pytest.mark.parametrize(
    "origin, is_pk, is_ref, expected",
    [
        (7, False, False, (7, None)),   # r=0：仅主通道
        (7, True, False, (7, None)),    # r=0：pk 无关
        (7, True, True, (7, 7)),        # r=1∧pk=1：双通道
        (7, False, True, (0, 7)),       # r=1∧pk=0：纯引用，主通道缺席 → GetTag 0
    ],
)
def test_truth_table_four_combinations(origin, is_pk, is_ref, expected):
    assert compute_tag_values(origin, is_pk, is_ref) == expected


def test_origin_zero_stays_zero():
    """origin=0 经真值表不产生非零输出（value/ref_value 均为 0/NULL）。"""
    assert compute_tag_values(0, False, True) == (0, 0)
    assert compute_tag_values(0, False, False) == (0, None)
