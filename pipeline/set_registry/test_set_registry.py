"""Tests for set_registry pipeline — step_build row construction, dbf/extractor wrapper steps."""

import logging
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.pipeline.set_registry.main import (
    step_build,
    step_card_set,
    step_event_map,
    step_tag_card_set,
)


# ═══════════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════════

@pytest.fixture
def tracker():
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    t = ErrorTracker(logger)
    t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
    return t


class _Fatal(Exception):
    pass


def _make_record(set_id=1, release_order=100, is_collectible=0,
                 is_expansion=0, craftable_when_wild=0,
                 set_filter_event=0, standard_event=0):
    return {
        "m_ID": set_id,
        "m_releaseOrder": release_order,
        "m_isCollectible": is_collectible,
        "m_isExpansionCardSet": is_expansion,
        "m_craftableWhenWild": craftable_when_wild,
        "m_setFilterEvent": set_filter_event,
        "m_standardEvent": standard_event,
    }


# ═══════════════════════════════════════════════════════════════════════════
# step_build
# ═══════════════════════════════════════════════════════════════════════════

class TestStepBuild:
    """step_build takes CARD_SET records + EventMap + TAG_CARD_SET enum → PG rows."""

    def test_basic_single_record(self, tracker):
        records = [_make_record(set_id=1, release_order=100,
                                is_collectible=1, is_expansion=0,
                                craftable_when_wild=0)]
        event_map = {}
        tag_card_set = {1: "BASIC"}

        rows = step_build(records, event_map, tag_card_set, tracker)

        assert rows == [(1, "BASIC", 100, True, False, False, "", "")]

    def test_multiple_records_sorted_by_id(self, tracker):
        records = [
            _make_record(set_id=30),
            _make_record(set_id=10),
            _make_record(set_id=20),
        ]
        tag_card_set = {10: "A", 20: "B", 30: "C"}

        rows = step_build(records, {}, tag_card_set, tracker)

        ids = [r[0] for r in rows]
        assert ids == [10, 20, 30]

    def test_skips_none_id(self, tracker):
        records = [
            _make_record(set_id=1),
            {"m_ID": None, "m_releaseOrder": 5},
            _make_record(set_id=2),
        ]
        tag_card_set = {1: "A", 2: "B"}

        rows = step_build(records, {}, tag_card_set, tracker)

        assert len(rows) == 2
        assert rows[0][0] == 1
        assert rows[1][0] == 2

    def test_skips_missing_id_key(self, tracker):
        records = [
            _make_record(set_id=1),
            {"m_releaseOrder": 5},  # no m_ID
        ]
        tag_card_set = {1: "A"}

        rows = step_build(records, {}, tag_card_set, tracker)

        assert len(rows) == 1
        assert rows[0][0] == 1

    def test_empty_input(self, tracker):
        rows = step_build([], {}, {}, tracker)
        assert rows == []

    # ── Boolean conversion ───────────────────────────────────────────────

    def test_is_collectible_true(self, tracker):
        records = [_make_record(set_id=1, is_collectible=1)]
        rows = step_build(records, {}, {}, tracker)
        assert rows[0][3] is True

    def test_is_collectible_false(self, tracker):
        records = [_make_record(set_id=1, is_collectible=0)]
        rows = step_build(records, {}, {}, tracker)
        assert rows[0][3] is False

    def test_is_expansion_true(self, tracker):
        records = [_make_record(set_id=1, is_expansion=1)]
        rows = step_build(records, {}, {}, tracker)
        assert rows[0][4] is True

    def test_is_expansion_false(self, tracker):
        records = [_make_record(set_id=1, is_expansion=0)]
        rows = step_build(records, {}, {}, tracker)
        assert rows[0][4] is False

    def test_craftable_when_wild_true(self, tracker):
        records = [_make_record(set_id=1, craftable_when_wild=1)]
        rows = step_build(records, {}, {}, tracker)
        assert rows[0][5] is True

    def test_craftable_when_wild_false(self, tracker):
        records = [_make_record(set_id=1, craftable_when_wild=0)]
        rows = step_build(records, {}, {}, tracker)
        assert rows[0][5] is False

    def test_missing_boolean_defaults_to_false(self, tracker):
        rec = {"m_ID": 1}
        rows = step_build([rec], {}, {}, tracker)
        assert rows[0][3] is False  # is_collectible
        assert rows[0][4] is False  # is_expansion
        assert rows[0][5] is False  # craftable_when_wild

    # ── Default values ───────────────────────────────────────────────────

    def test_missing_release_order_defaults_zero(self, tracker):
        rec = {"m_ID": 1}
        rows = step_build([rec], {}, {}, tracker)
        assert rows[0][2] == 0

    def test_missing_set_filter_event_defaults_zero(self, tracker):
        rec = {"m_ID": 1}
        rows = step_build([rec], {}, {}, tracker)
        assert rows[0][6] == ""  # 0 not in event_map → ""

    # ── event_map lookup ─────────────────────────────────────────────────

    def test_event_map_resolves_event_names(self, tracker):
        records = [_make_record(set_id=1, set_filter_event=10, standard_event=20)]
        event_map = {10: "always", 20: "pre_set_rotation_2026"}

        rows = step_build(records, event_map, {}, tracker)

        assert rows[0][6] == "always"
        assert rows[0][7] == "pre_set_rotation_2026"

    def test_event_map_missing_key_returns_empty(self, tracker):
        records = [_make_record(set_id=1, set_filter_event=99, standard_event=88)]
        event_map = {}

        rows = step_build(records, event_map, {}, tracker)

        assert rows[0][6] == ""
        assert rows[0][7] == ""

    def test_event_map_partial_match(self, tracker):
        records = [_make_record(set_id=1, set_filter_event=10, standard_event=99)]
        event_map = {10: "always"}

        rows = step_build(records, event_map, {}, tracker)

        assert rows[0][6] == "always"
        assert rows[0][7] == ""

    # ── enum_name lookup ─────────────────────────────────────────────────

    def test_enum_name_from_tag_card_set(self, tracker):
        records = [_make_record(set_id=1)]
        tag_card_set = {1: "ICECROWN"}

        rows = step_build(records, {}, tag_card_set, tracker)

        assert rows[0][1] == "ICECROWN"

    def test_enum_name_not_found_is_none(self, tracker):
        records = [_make_record(set_id=1)]
        tag_card_set = {}

        rows = step_build(records, {}, tag_card_set, tracker)

        assert rows[0][1] is None

    # ── Realistic multi-record scenario ──────────────────────────────────

    def test_realistic_mixed_records(self, tracker):
        records = [
            {"m_ID": 2, "m_releaseOrder": 1, "m_isCollectible": 1,
             "m_isExpansionCardSet": 0, "m_craftableWhenWild": 0,
             "m_setFilterEvent": 0, "m_standardEvent": 10},
            {"m_ID": 3, "m_releaseOrder": 3, "m_isCollectible": 1,
             "m_isExpansionCardSet": 0, "m_craftableWhenWild": 0,
             "m_setFilterEvent": 0, "m_standardEvent": 10},
            {"m_ID": 12, "m_releaseOrder": 1000, "m_isCollectible": 1,
             "m_isExpansionCardSet": 1, "m_craftableWhenWild": 1,
             "m_setFilterEvent": 0, "m_standardEvent": 10},
        ]
        tag_card_set = {2: "BASIC", 3: "EXPERT1", 12: "FP1"}
        event_map = {10: "pre_set_rotation_2016"}

        rows = step_build(records, event_map, tag_card_set, tracker)

        assert len(rows) == 3
        assert rows[0] == (2, "BASIC", 1, True, False, False, "", "pre_set_rotation_2016")
        assert rows[1] == (3, "EXPERT1", 3, True, False, False, "", "pre_set_rotation_2016")
        assert rows[2] == (12, "FP1", 1000, True, True, True, "", "pre_set_rotation_2016")


# ═══════════════════════════════════════════════════════════════════════════
# step_card_set
# ═══════════════════════════════════════════════════════════════════════════

class TestStepCardSet:
    def test_returns_records_on_success(self, tracker):
        mock_records = [{"m_ID": 1}, {"m_ID": 2}]
        with patch("src.pipeline.set_registry.main.dbf.read_records",
                   return_value=mock_records) as mock_read:
            result = step_card_set(tracker)
        mock_read.assert_called_once_with("CARD_SET")
        assert result == mock_records

    def test_fatal_on_error(self, tracker):
        with patch("src.pipeline.set_registry.main.dbf.read_records",
                   return_value={"error": "missing"}) as mock_read:
            with patch("src.pipeline.set_registry.main.dbf.is_error",
                       return_value=True):
                with patch("src.pipeline.set_registry.main.dbf.error_message",
                           return_value="asset not found"):
                    with pytest.raises(_Fatal):
                        step_card_set(tracker)


# ═══════════════════════════════════════════════════════════════════════════
# step_event_map
# ═══════════════════════════════════════════════════════════════════════════

class TestStepEventMap:
    def test_returns_event_map_on_success(self, tracker):
        mock_map = {10: "always", 20: "never"}
        with patch("src.pipeline.set_registry.main.dbf.read_event_map",
                   return_value=mock_map) as mock_read:
            result = step_event_map(tracker)
        mock_read.assert_called_once()
        assert result == mock_map

    def test_returns_empty_on_error(self, tracker):
        with patch("src.pipeline.set_registry.main.dbf.read_event_map",
                   return_value={"error": "missing"}) as mock_read:
            with patch("src.pipeline.set_registry.main.dbf.is_error",
                       return_value=True):
                with patch("src.pipeline.set_registry.main.dbf.error_message",
                           return_value="EventMap asset missing"):
                    result = step_event_map(tracker)
        assert result == {}
        assert tracker.error_count == 1

    def test_returns_empty_when_no_error_info(self, tracker):
        """dbf.error_message returns empty string → still returns {} gracefully."""
        with patch("src.pipeline.set_registry.main.dbf.read_event_map",
                   return_value={"error": "missing"}) as mock_read:
            with patch("src.pipeline.set_registry.main.dbf.is_error",
                       return_value=True):
                with patch("src.pipeline.set_registry.main.dbf.error_message",
                           return_value=""):
                    result = step_event_map(tracker)
        assert result == {}


# ═══════════════════════════════════════════════════════════════════════════
# step_tag_card_set
# ═══════════════════════════════════════════════════════════════════════════

class TestStepTagCardSet:
    def test_returns_enum_dict_on_success(self, tracker):
        mock_enum = {1: "BASIC", 2: "EXPERT1"}
        with patch("src.pipeline.set_registry.main.enum_extractor.extract",
                   return_value=mock_enum) as mock_extract:
            result = step_tag_card_set(tracker)
        mock_extract.assert_called_once_with("TAG_CARD_SET")
        assert result == mock_enum

    def test_fatal_on_error(self, tracker):
        with patch("src.pipeline.set_registry.main.enum_extractor.extract",
                   return_value={"error": "extraction failed"}) as mock_extract:
            with patch("src.pipeline.set_registry.main.enum_extractor.is_error",
                       return_value=True):
                with patch("src.pipeline.set_registry.main.enum_extractor.error_message",
                           return_value="ilspycmd crashed"):
                    with pytest.raises(_Fatal):
                        step_tag_card_set(tracker)
