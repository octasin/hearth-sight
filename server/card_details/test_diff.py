"""Tests for CardDiff — structured diff between two CardRecord stubs.

Uses SimpleNamespace stubs and mocks for set_registry / tag_enum
to avoid PG connections.
"""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from src.server.api.card_details.diff import CardDiff


# ── stub helpers ──────────────────────────────────────────────────────────


def _tv(v):
    """Create a tag-value stub with .origin_value."""
    return SimpleNamespace(origin_value=v)


def _card(raw_tags=None, asset=None, card_text=None, set_id=None, version_name="30.0"):
    """Create a CardRecord-like stub for diffing."""
    return SimpleNamespace(
        raw_tags=raw_tags or {},
        asset=asset or {},
        card_text=card_text,
        set_id=set_id,
        version_name=version_name,
    )


# ── tags ──────────────────────────────────────────────────────────────────


def test_tags_only_left():
    """Tag present only on left → changed=True, old_value=None."""
    left = _card(raw_tags={48: _tv(5)})
    right = _card(raw_tags={})
    diff = CardDiff(left, right)
    tags = diff.tags
    assert len(tags) == 1
    assert tags[0]["tag_id"] == 48
    assert tags[0]["changed"] is True
    assert tags[0]["new_value"] == 5
    assert tags[0]["old_value"] is None


def test_tags_only_right():
    """Tag present only on right → changed=True, new_value=None."""
    left = _card(raw_tags={})
    right = _card(raw_tags={48: _tv(5)})
    diff = CardDiff(left, right)
    tags = diff.tags
    assert len(tags) == 1
    assert tags[0]["changed"] is True
    assert tags[0]["new_value"] is None
    assert tags[0]["old_value"] == 5


def test_tags_same_value():
    """Same value on both sides → changed=False."""
    left = _card(raw_tags={48: _tv(5)})
    right = _card(raw_tags={48: _tv(5)})
    diff = CardDiff(left, right)
    tags = diff.tags
    assert tags[0]["changed"] is False
    assert tags[0]["new_value"] == 5
    assert tags[0]["old_value"] == 5


def test_tags_different_value():
    """Different values → changed=True."""
    left = _card(raw_tags={48: _tv(6)})
    right = _card(raw_tags={48: _tv(5)})
    diff = CardDiff(left, right)
    tags = diff.tags
    assert tags[0]["changed"] is True
    assert tags[0]["new_value"] == 6
    assert tags[0]["old_value"] == 5


def test_tags_multiple():
    """Multiple tags, some changed some not."""
    left = _card(raw_tags={48: _tv(6), 47: _tv(3)})
    right = _card(raw_tags={48: _tv(5), 47: _tv(3)})
    diff = CardDiff(left, right)
    tags = diff.tags
    assert len(tags) == 2
    changed = {t["tag_id"]: t["changed"] for t in tags}
    assert changed[48] is True
    assert changed[47] is False


def test_tags_metadata():
    """Tag metadata (name, display_name, type) is populated from tag_registry."""
    left = _card(raw_tags={48: _tv(5)})
    right = _card(raw_tags={})
    diff = CardDiff(left, right)
    tags = diff.tags
    # tag 48 = COST in tag_registry
    assert tags[0]["name"] == "COST"
    assert tags[0]["display_name"] == "费用"
    assert tags[0]["type"] == "scalar"


def test_tags_scalar_no_label():
    """Scalar-type tag has no enum_ref → old_label/new_label are None."""
    left = _card(raw_tags={48: _tv(5)})
    right = _card(raw_tags={48: _tv(3)})
    diff = CardDiff(left, right)
    tags = diff.tags
    assert tags[0]["old_label"] is None
    assert tags[0]["new_label"] is None


def test_tags_enum_resolve_label():
    """Enum-type tag gets label via tag_enum.  Mock tag_enum to avoid PG."""
    left = _card(raw_tags={202: _tv(4)})   # CARDTYPE, enum s_cardTypeNames
    right = _card(raw_tags={})

    mock_te = SimpleNamespace()
    mock_te.get_label = lambda variant, value: "随从" if value == 4 else None
    mock_te.parse_bitfield = lambda variant, value: None

    with patch("src.server.api.card_details.diff.tag_enum", mock_te):
        diff = CardDiff(left, right)
        tags = diff.tags
    assert tags[0]["new_label"] == "随从"
    assert tags[0]["old_label"] is None


# ── asset ─────────────────────────────────────────────────────────────────


def test_asset_locale_field_different():
    """Locale field compared by self.locale — different → changed=True."""
    left = _card(asset={"m_name": {"zhCN": "火球", "enUS": "Fireball"}})
    right = _card(asset={"m_name": {"zhCN": "火球术", "enUS": "Fireball"}})
    diff = CardDiff(left, right, locale="zhCN")
    assets = diff.asset
    name = next(a for a in assets if a["field"] == "m_name")
    assert name["changed"] is True
    assert name["new_value"] == "火球"
    assert name["old_value"] == "火球术"


def test_asset_locale_field_same():
    """Locale field same → changed=False."""
    left = _card(asset={"m_name": {"zhCN": "火球", "enUS": "Fireball"}})
    right = _card(asset={"m_name": {"zhCN": "火球", "enUS": "Fireball"}})
    diff = CardDiff(left, right, locale="zhCN")
    assets = diff.asset
    name = next(a for a in assets if a["field"] == "m_name")
    assert name["changed"] is False
    assert name["new_value"] == "火球"
    assert name["old_value"] == "火球"


def test_asset_locale_field_enUS():
    """Locale field compared in specified locale."""
    left = _card(asset={"m_name": {"zhCN": "火球", "enUS": "Fireball!"}})
    right = _card(asset={"m_name": {"zhCN": "火球", "enUS": "Fireball"}})
    diff = CardDiff(left, right, locale="enUS")
    assets = diff.asset
    name = next(a for a in assets if a["field"] == "m_name")
    assert name["changed"] is True
    assert name["new_value"] == "Fireball!"
    assert name["old_value"] == "Fireball"


def test_asset_non_locale_field_different():
    """Non-locale field, different values → changed=True."""
    left = _card(asset={"m_id": 100})
    right = _card(asset={"m_id": 200})
    diff = CardDiff(left, right)
    assets = diff.asset
    id_field = next(a for a in assets if a["field"] == "m_id")
    assert id_field["changed"] is True
    assert id_field["new_value"] == 100
    assert id_field["old_value"] == 200


def test_asset_non_locale_field_same():
    """Non-locale field same → changed=False."""
    left = _card(asset={"m_id": 100})
    right = _card(asset={"m_id": 100})
    diff = CardDiff(left, right)
    assets = diff.asset
    id_field = next(a for a in assets if a["field"] == "m_id")
    assert id_field["changed"] is False


def test_asset_only_left():
    """Field present only on left → old_value is None."""
    left = _card(asset={"m_name": {"zhCN": "火球"}})
    right = _card(asset={})
    diff = CardDiff(left, right)
    assets = diff.asset
    name = next(a for a in assets if a["field"] == "m_name")
    assert name["changed"] is True
    assert name["new_value"] == "火球"
    assert name["old_value"] is None


def test_asset_non_locale_missing_as_none():
    """Non-locale field missing from one side → None."""
    left = _card(asset={"m_id": 100})
    right = _card(asset={})
    diff = CardDiff(left, right)
    assets = diff.asset
    id_field = next(a for a in assets if a["field"] == "m_id")
    assert id_field["changed"] is True
    assert id_field["new_value"] == 100
    assert id_field["old_value"] is None


# ── text ──────────────────────────────────────────────────────────────────


def test_text_both_none():
    """Both card_text None → empty list."""
    left = _card(card_text=None)
    right = _card(card_text=None)
    diff = CardDiff(left, right)
    assert diff.text == []


def test_text_left_none():
    """Left is None, right has text → all changed=True."""
    left = _card(card_text=None)
    right = _card(card_text={
        "raw_text": {"zhCN": "造成6点伤害"},
        "html_text": {"zhCN": "造成6点伤害"},
        "export_text": {"zhCN": "造成6点伤害"},
        "plain_text": {"zhCN": "造成6点伤害"},
        "text_builder_type": 1,
        "text_builder_name": "标准",
    })
    diff = CardDiff(left, right)
    text_fields = diff.text
    assert len(text_fields) == 5  # 4 text fields + text_builder_type
    for f in text_fields:
        assert f["changed"] is True
        if f["field"] != "text_builder_type":
            assert f["new_value"] == ""


def test_text_different_raw():
    """Different raw_text → changed=True."""
    left = _card(card_text={"raw_text": {"zhCN": "造成6点伤害"}, "text_builder_type": 1})
    right = _card(card_text={"raw_text": {"zhCN": "造成4点伤害"}, "text_builder_type": 1})
    diff = CardDiff(left, right)
    raw = next(t for t in diff.text if t["field"] == "raw_text")
    assert raw["changed"] is True
    assert raw["new_value"] == "造成6点伤害"
    assert raw["old_value"] == "造成4点伤害"


def test_text_different_builder_type():
    """Different text_builder_type → changed=True."""
    left = _card(card_text={"text_builder_type": 2, "text_builder_name": "关键词"})
    right = _card(card_text={"text_builder_type": 1, "text_builder_name": "标准"})
    diff = CardDiff(left, right)
    btype = next(t for t in diff.text if t["field"] == "text_builder_type")
    assert btype["changed"] is True
    assert btype["new_value"] == 2
    assert btype["old_value"] == 1
    assert btype["new_label"] == "关键词"
    assert btype["old_label"] == "标准"


def test_text_same():
    """Same text → all changed=False."""
    ct = {"raw_text": {"zhCN": "造成6点伤害"}, "text_builder_type": 1}
    left = _card(card_text=ct)
    right = _card(card_text=ct)
    diff = CardDiff(left, right)
    for f in diff.text:
        assert f["changed"] is False


def test_text_enUS_locale():
    """Text comparison in enUS locale."""
    left = _card(card_text={"raw_text": {"zhCN": "火球", "enUS": "Fireball!"}})
    right = _card(card_text={"raw_text": {"zhCN": "火球", "enUS": "Fireball"}})
    diff = CardDiff(left, right, locale="enUS")
    raw = next(t for t in diff.text if t["field"] == "raw_text")
    assert raw["changed"] is True
    assert raw["new_value"] == "Fireball!"
    assert raw["old_value"] == "Fireball"


# ── set ───────────────────────────────────────────────────────────────────


def test_set_different():
    """Different set_id → changed=True."""
    left = _card(set_id=3)
    right = _card(set_id=2)

    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: {3: "经典", 2: "基本"}.get(sid, "")

    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        s = diff.set
    assert s["changed"] is True
    assert s["new_set_id"] == 3
    assert s["old_set_id"] == 2
    assert s["new_name"] == "经典"
    assert s["old_name"] == "基本"


def test_set_same():
    """Same set_id → changed=False."""
    left = _card(set_id=3)
    right = _card(set_id=3)

    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: "经典" if sid == 3 else ""

    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        s = diff.set
    assert s["changed"] is False
    assert s["new_set_id"] == 3
    assert s["old_set_id"] == 3


def test_set_both_none():
    """Both set_id None → changed=False."""
    left = _card(set_id=None)
    right = _card(set_id=None)

    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: None if sid is None else ""

    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        s = diff.set
    assert s["changed"] is False
    assert s["new_set_id"] is None
    assert s["old_set_id"] is None


def test_set_left_none():
    """Left set_id None, right has value."""
    left = _card(set_id=None)
    right = _card(set_id=3)

    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: "经典" if sid == 3 else None

    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        s = diff.set
    assert s["changed"] is True
    assert s["new_set_id"] is None
    assert s["old_set_id"] == 3


# ── has_changes ───────────────────────────────────────────────────────────


def test_has_changes_all_same():
    """All fields identical → has_changes=False."""
    ct = {"raw_text": {"zhCN": "造成6点伤害"}, "text_builder_type": 1}
    left = _card(
        raw_tags={48: _tv(5)},
        asset={"m_name": {"zhCN": "火球"}},
        card_text=ct,
        set_id=3,
    )
    right = _card(
        raw_tags={48: _tv(5)},
        asset={"m_name": {"zhCN": "火球"}},
        card_text=ct,
        set_id=3,
    )
    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: ""

    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        assert diff.has_changes is False


def test_has_changes_tag_diff():
    """Tag changed → has_changes=True."""
    left = _card(raw_tags={48: _tv(6)})
    right = _card(raw_tags={48: _tv(5)})
    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: ""
    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        assert diff.has_changes is True


def test_has_changes_asset_diff():
    """Asset changed → has_changes=True."""
    left = _card(asset={"m_name": {"zhCN": "火球"}})
    right = _card(asset={"m_name": {"zhCN": "火球术"}})
    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: ""
    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        assert diff.has_changes is True


def test_has_changes_text_diff():
    """Text changed → has_changes=True."""
    left = _card(card_text={"raw_text": {"zhCN": "A"}, "text_builder_type": 1})
    right = _card(card_text={"raw_text": {"zhCN": "B"}, "text_builder_type": 1})
    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: ""
    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        assert diff.has_changes is True


def test_has_changes_set_diff():
    """Set changed → has_changes=True."""
    left = _card(set_id=3)
    right = _card(set_id=2)
    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: ""
    with patch("src.server.api.card_details.diff.set_registry", mock_sr):
        diff = CardDiff(left, right)
        assert diff.has_changes is True
