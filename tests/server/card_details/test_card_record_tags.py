"""Tests for CardRecord tag 读取——value/ref_value 物化列包装 + TryGetValue 缺省 0。

record 层读列零现算（decision 2026-08-23-tag-value-single-read-point），
唯一保留的逻辑是缺键语义（游戏 TagMap TryGetValue 缺省 0）。
"""

from src.server.api.card_details.record.card import CardRecord, TagValue


def _record_with(*tag_values: tuple[int, TagValue]) -> CardRecord:
    card = CardRecord(1, 1)
    card.raw_tags = dict(tag_values)  # cached_property 遮蔽注入，免 DB
    return card


def test_get_tag_reads_value_column():
    card = _record_with((48, TagValue(5, False, False, 5, None)))
    assert card.get_tag(48) == 5


def test_get_tag_pure_reference_row_reads_zero():
    """r=1∧pk=0 行 value 列为 0——列里存的就是 GetTag 结果，无需现算。"""
    card = _record_with((415, TagValue(3, False, True, 0, 3)))
    assert card.get_tag(415) == 0
    assert card.get_ref_tag(415) == 3


def test_missing_tag_defaults_to_zero():
    card = _record_with((48, TagValue(5, False, False, 5, None)))
    assert card.get_tag(999) == 0
    assert card.get_ref_tag(999) == 0


def test_get_ref_tag_null_ref_value_defaults_to_zero():
    """r=0 行 ref_value 为 NULL → 0（TryGetValue 缺省）。"""
    card = _record_with((202, TagValue(3, False, False, 3, None)))
    assert card.get_ref_tag(202) == 0


def test_origin_channel_unchanged():
    card = _record_with((415, TagValue(3, False, True, 0, 3)))
    assert card.get_origin_tag(415) == 3
    assert card.exists(415) is True
    assert card.exists(999) is False
