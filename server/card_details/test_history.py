"""Tests for version history diff — pure-function comparison helpers.

Mock tag_enum / set_registry to avoid PG connections.
"""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from src.server.api.card_details.history import (
    _diff_tags,
    _diff_asset,
    _diff_text,
    _diff_set,
    _enrich_text_diffs,
    _enrich_asset_diffs,
    build_history,
)

# ── stub data ──────────────────────────────────────────────────────────────

_TAG_META = {
    "48": {"game_tag_name": "COST", "name": "费用", "type": "scalar"},
    "202": {"game_tag_name": "CARDTYPE", "name": "类型", "type": "enum", "enum_ref": "s_cardTypeNames"},
    "199": {"game_tag_name": "CLASS", "name": "职业", "type": "enum", "enum_ref": "s_classNames"},
    "1430": {"game_tag_name": "CARDTEXT", "name": "描述", "type": "string"},
}


# ── _diff_tags ──────────────────────────────────────────────────────────────


def test_tags_only_changed():
    """Same value → excluded; different → included; new → included."""
    old = {48: 3, 202: 4}
    new = {48: 3, 202: 5, 199: 7}  # 48 same, 202 changed, 199 added
    mock_te = SimpleNamespace()
    mock_te.get_label = lambda v, val: None
    mock_te.parse_bitfield = lambda v, val: []

    result = _diff_tags(old, new, _TAG_META, mock_te)
    assert len(result) == 2
    ids = {r["tag_id"] for r in result}
    assert ids == {202, 199}


def test_tags_removed():
    """Tag present only in old → included as changed (new_value=None)."""
    old = {48: 3}
    new = {}
    mock_te = SimpleNamespace()
    mock_te.get_label = lambda v, val: None
    mock_te.parse_bitfield = lambda v, val: []

    result = _diff_tags(old, new, _TAG_META, mock_te)
    assert len(result) == 1
    assert result[0]["tag_id"] == 48
    assert result[0]["old_value"] == 3
    assert result[0]["new_value"] is None


def test_tags_no_changes_empty():
    """All tags identical → empty result."""
    old = {48: 3, 202: 4}
    new = {48: 3, 202: 4}
    mock_te = SimpleNamespace()
    mock_te.get_label = lambda v, val: None
    mock_te.parse_bitfield = lambda v, val: []

    result = _diff_tags(old, new, _TAG_META, mock_te)
    assert result == []


def test_tags_metadata_populated():
    """Tag result has name, display_name, type from tag_registry."""
    old = {}
    new = {48: 3}
    mock_te = SimpleNamespace()
    mock_te.get_label = lambda v, val: None
    mock_te.parse_bitfield = lambda v, val: []

    result = _diff_tags(old, new, _TAG_META, mock_te)
    assert result[0]["name"] == "COST"
    assert result[0]["display_name"] == "费用"
    assert result[0]["type"] == "scalar"


def test_tags_scalar_no_label():
    """Scalar tag — old_label / new_label are None."""
    old = {48: 2}
    new = {48: 3}
    mock_te = SimpleNamespace()
    mock_te.get_label = lambda v, val: None
    mock_te.parse_bitfield = lambda v, val: []

    result = _diff_tags(old, new, _TAG_META, mock_te)
    assert result[0]["old_label"] is None
    assert result[0]["new_label"] is None


def test_tags_enum_resolve_label():
    """Enum tag — label resolved via tag_enum.get_label."""
    old = {}
    new = {202: 4}
    mock_te = SimpleNamespace()
    mock_te.get_label = lambda v, val: "随从" if val == 4 else None
    mock_te.parse_bitfield = lambda v, val: []

    result = _diff_tags(old, new, _TAG_META, mock_te)
    assert result[0]["new_label"] == "随从"
    assert result[0]["old_label"] is None


def test_tags_unknown_tag_id_metadata():
    """Tag id not in tag_registry → empty name/display_name, type 'unknown'."""
    old = {}
    new = {99999: 1}
    mock_te = SimpleNamespace()
    mock_te.get_label = lambda v, val: None
    mock_te.parse_bitfield = lambda v, val: []

    result = _diff_tags(old, new, _TAG_META, mock_te)
    assert result[0]["name"] == ""
    assert result[0]["display_name"] == ""
    assert result[0]["type"] == "unknown"


# ── _diff_asset ─────────────────────────────────────────────────────────────


def test_asset_only_changed():
    """Only fields that differ are returned."""
    old = {"m_name": "火球", "m_cost": 3}
    new = {"m_name": "火球术", "m_cost": 3}
    result = _diff_asset(old, new)
    assert len(result) == 1
    assert result[0]["field"] == "m_name"
    assert result[0]["old_value"] == "火球"
    assert result[0]["new_value"] == "火球术"


def test_asset_new_field():
    """Field present only in new → included."""
    old = {}
    new = {"m_name": "火球"}
    result = _diff_asset(old, new)
    assert len(result) == 1
    assert result[0]["old_value"] is None
    assert result[0]["new_value"] == "火球"


def test_asset_removed_field():
    """Field present only in old → included."""
    old = {"m_name": "火球"}
    new = {}
    result = _diff_asset(old, new)
    assert len(result) == 1
    assert result[0]["old_value"] == "火球"
    assert result[0]["new_value"] is None


def test_asset_no_changes():
    """All fields identical → empty result."""
    old = {"m_name": "火球", "m_cost": 3}
    new = {"m_name": "火球", "m_cost": 3}
    result = _diff_asset(old, new)
    assert result == []


# ── _diff_text ──────────────────────────────────────────────────────────────


def test_text_no_changes():
    """Same text → empty result."""
    old = {"raw_text": "text", "html_text": "<b>t</b>", "plain_text": "t", "export_text": "t", "text_builder_type": 1}
    new = {"raw_text": "text", "html_text": "<b>t</b>", "plain_text": "t", "export_text": "t", "text_builder_type": 1}
    result = _diff_text(old, new)
    assert result == []


def test_text_body_changed():
    """Changed text body → included."""
    old = {"raw_text": "old", "html_text": "", "plain_text": "", "export_text": "", "text_builder_type": 1}
    new = {"raw_text": "new", "html_text": "", "plain_text": "", "export_text": "", "text_builder_type": 1}
    result = _diff_text(old, new)
    assert len(result) == 1
    assert result[0]["field"] == "raw_text"


def test_text_builder_type_changed():
    """Changed text_builder_type → included."""
    old = {"raw_text": "", "html_text": "", "plain_text": "", "export_text": "", "text_builder_type": 1}
    new = {"raw_text": "", "html_text": "", "plain_text": "", "export_text": "", "text_builder_type": 3}
    result = _diff_text(old, new)
    assert len(result) == 1
    assert result[0]["field"] == "text_builder_type"


def test_text_builder_type_with_names():
    """When builder_type_names is provided, labels are included for text_builder_type changes."""
    old = {"raw_text": "", "html_text": "", "plain_text": "", "export_text": "", "text_builder_type": 1}
    new = {"raw_text": "", "html_text": "", "plain_text": "", "export_text": "", "text_builder_type": 3}
    names = {1: "CardTextBuilder", 3: "QuestTextBuilder"}
    result = _diff_text(old, new, builder_type_names=names)
    assert len(result) == 1
    assert result[0]["field"] == "text_builder_type"
    assert result[0]["old_label"] == "CardTextBuilder"
    assert result[0]["new_label"] == "QuestTextBuilder"


def test_text_old_none():
    """Card had no text in old version → treated as empty strings."""
    result = _diff_text(
        None,
        {"raw_text": "new", "html_text": "", "plain_text": "", "export_text": "", "text_builder_type": 1},
    )
    assert len(result) == 2  # raw_text changed + text_builder_type changed
    fields = {r["field"] for r in result}
    assert fields == {"raw_text", "text_builder_type"}


def test_text_new_none():
    """Card has no text in new version → all fields treated as empty."""
    result = _diff_text(
        {"raw_text": "old", "html_text": "", "plain_text": "", "export_text": "", "text_builder_type": 1},
        None,
    )
    assert len(result) == 2
    fields = {r["field"] for r in result}
    assert fields == {"raw_text", "text_builder_type"}


def test_text_both_none():
    """No text in either version → empty."""
    result = _diff_text(None, None)
    assert result == []


# ── _diff_set ───────────────────────────────────────────────────────────────


def test_set_changed():
    """Different set_id → changed=True with both names."""
    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: {3: "经典", 5: "纳克萨玛斯"}.get(sid, "")

    result = _diff_set(3, 5, mock_sr, locale="zhCN")
    assert result["changed"] is True
    assert result["old_set_id"] == 3
    assert result["new_set_id"] == 5
    assert result["old_name"] == "经典"
    assert result["new_name"] == "纳克萨玛斯"


def test_set_unchanged():
    """Same set_id → changed=False."""
    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: "经典" if sid == 3 else ""

    result = _diff_set(3, 3, mock_sr, locale="zhCN")
    assert result["changed"] is False
    assert result["old_set_id"] == 3
    assert result["new_set_id"] == 3
    assert result["old_name"] == "经典"
    assert result["new_name"] == "经典"


def test_set_none_values():
    """Both set_ids are None → unchanged."""
    mock_sr = SimpleNamespace()
    mock_sr.name = lambda sid, loc: ""

    result = _diff_set(None, None, mock_sr)
    assert result["changed"] is False
    assert result["old_set_id"] is None
    assert result["new_set_id"] is None


# ── build_history (integration with mocked cursor) ──────────────────────────


def _mock_cursor(rows_by_query):
    """Simulate sequential cursor.execute() calls.

    Each entry in *rows_by_query* is either:
    - a plain list (data only, .description raises NotImplementedError)
    - a (data, description) tuple where *data* is a fetchall list and
      *description* is a list of (name,) tuples.
    """
    results = iter(rows_by_query)

    class FakeCursor:
        def execute(self, sql, params=None):
            item = next(results)
            if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], list):
                self._last_fetchall, self._description = item
            else:
                self._last_fetchall = item
                self._description = None

        def fetchall(self):
            return self._last_fetchall

        @property
        def description(self):
            if self._description is not None:
                return self._description
            raise NotImplementedError("unexpected .description access")

    return FakeCursor()


# Shorthand description for asset rows: (version_id, m_id)
_ASSET_DESC = [("version_id",), ("m_id",)]


def _mk_asset_data(rows):
    """Wrap asset data rows with a description for SELECT *."""
    return (rows, _ASSET_DESC)


def _mock_conn(cursor):
    return SimpleNamespace(cursor=lambda: cursor)


def test_build_history_single_version():
    """Card exists in only one version → empty history."""
    cur = _mock_cursor([
        [(1, "30.0.0")],  # versions query
    ])
    conn = _mock_conn(cur)
    result = build_history(123, conn)
    assert result["dbf_id"] == 123
    assert len(result["versions"]) == 1
    assert result["history"] == []


def test_build_history_two_versions_no_changes():
    """Two versions, no changes → empty history.

    Queries: versions, asset (with desc), tags, text, set.
    """
    cur = _mock_cursor([
        [(1, "30.0.0"), (2, "30.2.0")],                           # versions
        _mk_asset_data([(1, 123, "火球"), (2, 123, "火球")]),     # asset (vid, m_id, m_name)
        [(1, 48, 3), (2, 48, 3)],                                  # tags
        [(1, 1, "t", "<b>t</b>", "t", "t"),                       # text (v1)
         (2, 1, "t", "<b>t</b>", "t", "t")],                      # text (v2)
        [(1, 3), (2, 3)],                                           # set (unchanged)
    ])
    conn = _mock_conn(cur)
    result = build_history(123, conn)
    assert result["dbf_id"] == 123
    assert len(result["versions"]) == 2
    assert result["history"] == []


def test_build_history_two_versions_with_changes():
    """Two versions with a tag change → one history entry."""
    cur = _mock_cursor([
        [(1, "30.0.0"), (2, "30.2.0")],
        _mk_asset_data([]),                                          # no asset rows (extra cols only)
        [(1, 48, 3), (2, 48, 4)],                                    # tag 48: 3→4
        [(1, 1, "", "", "", ""), (2, 1, "", "", "", "")],
        [(1, 3), (2, 3)],
    ])
    conn = _mock_conn(cur)
    result = build_history(123, conn)
    assert len(result["history"]) == 1
    entry = result["history"][0]
    assert entry["from"]["version_id"] == 1
    assert entry["to"]["version_id"] == 2
    assert len(entry["tags"]) == 1
    assert entry["tags"][0]["tag_id"] == 48
    assert entry["tags"][0]["old_value"] == 3
    assert entry["tags"][0]["new_value"] == 4
    assert entry["asset"] == []
    assert entry["text"] == []
    assert entry["set"]["changed"] is False


def test_build_history_three_versions_skip_unchanged():
    """v1→v2 changed, v2→v3 unchanged → only one history entry."""
    cur = _mock_cursor([
        [(1, "30.0.0"), (2, "30.2.0"), (3, "31.0.0")],
        _mk_asset_data([]),
        [(1, 48, 3), (2, 48, 4), (3, 48, 4)],    # tag changes only v1→v2
        [(1, 1, "", "", "", ""), (2, 1, "", "", "", ""), (3, 1, "", "", "", "")],
        [(1, 3), (2, 3), (3, 3)],
    ])
    conn = _mock_conn(cur)
    result = build_history(123, conn)
    assert len(result["history"]) == 1
    assert result["history"][0]["from"]["version_id"] == 1
    assert result["history"][0]["to"]["version_id"] == 2


# ── _enrich_text_diffs ─────────────────────────────────────────────────────


def test_enrich_text_diffs_adds_diff_html():
    """Text body fields get diff_html; non-text fields do not."""
    entries = [
        {"field": "raw_text", "changed": True, "old_value": "造成3点伤害", "new_value": "造成5点伤害"},
        {"field": "text_builder_type", "changed": True, "old_value": 1, "new_value": 3},
    ]
    _enrich_text_diffs(entries)
    assert "diff_html" in entries[0]
    assert "diff-old" in entries[0]["diff_html"]
    assert "diff-new" in entries[0]["diff_html"]
    assert "diff_html" not in entries[1]


def test_enrich_text_diffs_empty_old():
    """Empty old_value → all text shown as new-only."""
    entries = [
        {"field": "html_text", "changed": True, "old_value": "", "new_value": "<b>战吼</b>"},
    ]
    _enrich_text_diffs(entries)
    assert "diff_html" in entries[0]
    assert "diff-new" in entries[0]["diff_html"]


def test_enrich_text_diffs_no_changes_no_diff_html():
    """Text field with no actual change shouldn't have been passed in (changed=False),
    but if it somehow is, diff_html is empty."""
    entries = [
        {"field": "plain_text", "changed": True, "old_value": "相同", "new_value": "相同"},
    ]
    _enrich_text_diffs(entries)
    # diff_version_text returns new_value as-is when equal
    assert entries[0]["diff_html"] == "相同"


# ── _enrich_asset_diffs ────────────────────────────────────────────────────


def test_enrich_asset_string_field():
    """String asset field gets diff_html (m_noteminiguid is the exception — tested separately)."""
    entries = [
        {"field": "m_name", "changed": True, "old_value": "abc", "new_value": "abd"},
    ]
    _enrich_asset_diffs(entries)
    assert "diff_html" in entries[0]
    assert "diff-old" in entries[0]["diff_html"]


def test_enrich_asset_skip_noteminiguid():
    """m_noteminiguid should NOT get diff_html even though it's a string field."""
    entries = [
        {"field": "m_noteminiguid", "changed": True, "old_value": "abc123", "new_value": "def456"},
    ]
    _enrich_asset_diffs(entries)
    assert "diff_html" not in entries[0]


def test_enrich_asset_locale_string_field():
    """locale_string asset field gets diff_html."""
    entries = [
        {"field": "m_name", "changed": True, "old_value": "火球", "new_value": "冰箭"},
    ]
    _enrich_asset_diffs(entries)
    assert "diff_html" in entries[0]
    assert "diff-old" in entries[0]["diff_html"]
    assert "diff-new" in entries[0]["diff_html"]


def test_enrich_asset_number_field_skipped():
    """Number asset field should NOT get diff_html."""
    entries = [
        {"field": "m_cost", "changed": True, "old_value": 3, "new_value": 5},
    ]
    _enrich_asset_diffs(entries)
    assert "diff_html" not in entries[0]


def test_enrich_asset_unknown_field_skipped():
    """Unknown field (not in card_asset_registry) should NOT get diff_html."""
    entries = [
        {"field": "some_unknown", "changed": True, "old_value": "a", "new_value": "b"},
    ]
    _enrich_asset_diffs(entries)
    assert "diff_html" not in entries[0]
