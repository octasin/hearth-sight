"""Tests for card_asset_data pipeline — type inference, DDL, set timing."""

import logging
from unittest.mock import MagicMock, patch

import pytest

from src.infra.locale_text import LOCALES
from src.infra.logging import ErrorTracker
from src.infra.dbf import dbf
from src.pipeline.card_asset_data.main import (
    infer_field_type,
    normalize_pg_type,
    get_dbf_value,
    resolve_set_id,
    step_parse_set_timing,
    _create_table,
    _migrate_table,
    _ensure_indexes,
    _clean_card,
)


@pytest.fixture
def tracker():
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    t = ErrorTracker(logger)
    t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
    return t


class _Fatal(Exception):
    pass


def _sample(data_list):
    """Build sample list from data dicts: [(i, data), ...]."""
    return list(enumerate(data_list))


# ══════════════════════════════════════════════════════════════════════════
# infer_field_type
# ══════════════════════════════════════════════════════════════════════════

class TestInferFieldType:
    def test_locale_text(self, tracker):
        data = {"m_name": {loc: f"v_{loc}" for loc in LOCALES}}
        result = infer_field_type("m_name", _sample([data]), tracker)
        assert result == "locale_text"

    def test_locale_dict_incomplete_fatal(self, tracker):
        data = {"m_name": {"enUS": "hello"}}
        with pytest.raises(_Fatal):
            infer_field_type("m_name", _sample([data]), tracker)

    def test_locale_dict_extra_keys_fatal(self, tracker):
        d = {loc: f"v_{loc}" for loc in LOCALES}
        d["not_a_locale"] = "x"
        with pytest.raises(_Fatal):
            infer_field_type("m_name", _sample([{"m_name": d}]), tracker)

    def test_integer(self, tracker):
        result = infer_field_type("m_id", _sample([{"m_id": 42}]), tracker)
        assert result == "integer"

    def test_bool_is_text(self, tracker):
        result = infer_field_type("m_flag", _sample([{"m_flag": True}]), tracker)
        assert result == "text"

    def test_string(self, tracker):
        result = infer_field_type("m_guid", _sample([{"m_guid": "abc"}]), tracker)
        assert result == "text"

    def test_none_skipped(self, tracker):
        result = infer_field_type(
            "m_name",
            [(0, {"m_name": None}), (1, {"m_name": {loc: "x" for loc in LOCALES}})],
            tracker,
        )
        assert result == "locale_text"

    def test_all_null_returns_none(self, tracker):
        result = infer_field_type(
            "m_name",
            _sample([{"m_name": None}, {"m_name": None}]),
            tracker,
        )
        assert result is None

    def test_unknown_type_fatal(self, tracker):
        with pytest.raises(_Fatal):
            infer_field_type("m_list", _sample([{"m_list": [1, 2, 3]}]), tracker)


# ══════════════════════════════════════════════════════════════════════════
# normalize_pg_type
# ══════════════════════════════════════════════════════════════════════════

class TestNormalizePgType:
    def test_int4(self):
        assert normalize_pg_type("int4") == "integer"

    def test_int8(self):
        assert normalize_pg_type("int8") == "integer"

    def test_float8(self):
        assert normalize_pg_type("float8") == "text"

    def test_text(self):
        assert normalize_pg_type("text") == "text"

    def test_locale_text(self):
        assert normalize_pg_type("locale_text") == "locale_text"

    def test_unknown(self):
        assert normalize_pg_type("custom_type") == "custom_type"


# ══════════════════════════════════════════════════════════════════════════
# get_dbf_value
# ══════════════════════════════════════════════════════════════════════════

class TestGetDbfValue:
    def test_exact_match(self):
        data = {"m_name": "hello"}
        assert get_dbf_value(data, "m_name") == "hello"

    def test_case_insensitive(self):
        data = {"m_TextInHand": "text"}
        assert get_dbf_value(data, "m_textinhand") == "text"

    def test_missing(self):
        assert get_dbf_value({"m_name": "x"}, "m_notexist") is None

    def test_first_match(self):
        data = {"m_Name": "first", "m_name": "second"}
        # Python 3.7+ preserves insertion order; first key wins
        result = get_dbf_value(data, "m_name")
        assert result == "first"


# ══════════════════════════════════════════════════════════════════════════
# resolve_set_id
# ══════════════════════════════════════════════════════════════════════════

class TestResolveSetId:
    def test_always_priority(self, tracker):
        entries = [(5, 100), (10, 200)]
        event_map = {5: "always", 10: "post_rotation"}
        sid = resolve_set_id(1, entries, event_map, tracker)
        assert sid == 100

    def test_post_first_wins(self, tracker):
        entries = [(5, 100)]
        event_map = {5: "post_rotation"}
        sid = resolve_set_id(1, entries, event_map, tracker)
        assert sid == 100

    def test_pre_discarded(self, tracker):
        entries = [(5, 100)]
        event_map = {5: "pre_rotation"}
        sid = resolve_set_id(1, entries, event_map, tracker)
        assert sid is None

    def test_unknown_event_type(self, tracker):
        sid = resolve_set_id(1, [(5, 100)], {5: "weird_event"}, tracker)
        assert sid is None
        assert tracker.error_count >= 1

    def test_multiple_post_different_set_ids_warns(self, tracker):
        entries = [(5, 100), (10, 200)]
        event_map = {5: "post_a", 10: "post_b"}
        sid = resolve_set_id(1, entries, event_map, tracker)
        assert sid == 100  # first wins

    def test_event_not_in_map_skipped(self, tracker):
        entries = [(99, 999), (5, 100)]
        event_map = {5: "always"}
        sid = resolve_set_id(1, entries, event_map, tracker)
        assert sid == 100


# ══════════════════════════════════════════════════════════════════════════
# step_parse_set_timing
# ══════════════════════════════════════════════════════════════════════════

class TestStepParseSetTiming:
    def test_returns_set_map(self, tracker):
        records = [
            {"m_cardId": 1, "m_eventTimingEvent": 5, "m_cardSetId": 100},
            {"m_cardId": 2, "m_eventTimingEvent": 10, "m_cardSetId": 200},
        ]
        with patch.object(dbf, "read_records", return_value=records):
            result = step_parse_set_timing(
                {5: "always", 10: "always"}, tracker)
        assert result == {1: 100, 2: 200}

    def test_dbf_error_returns_empty(self, tracker):
        with patch.object(dbf, "read_records", return_value=dbf._err("fail")):
            result = step_parse_set_timing({}, tracker)
        assert result == {}
        assert tracker.error_count == 1


# ══════════════════════════════════════════════════════════════════════════
# _create_table
# ══════════════════════════════════════════════════════════════════════════

class TestCreateTable:
    def test_generates_correct_ddl(self, tracker):
        inferred = {
            "m_id": "integer",
            "m_name": "locale_text",
            "m_cost": "integer",
        }
        conn = MagicMock()
        cur = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur

        _create_table(conn, inferred, tracker)

        ddl = cur.execute.call_args[0][0]
        assert "CREATE TABLE card_asset_data" in ddl
        assert "version_id INTEGER NOT NULL" in ddl
        assert "set_id INTEGER" in ddl
        assert "PRIMARY KEY (version_id, m_id)" in ddl
        assert "PARTITION BY LIST (version_id)" in ddl
        # Columns appear in dict insertion order: m_id, m_name, m_cost
        m_cost_idx = ddl.index("m_cost")
        m_id_idx = ddl.index("m_id")
        m_name_idx = ddl.index("m_name")
        assert m_id_idx < m_name_idx < m_cost_idx


# ══════════════════════════════════════════════════════════════════════════
# _migrate_table — add / type change / remove
# ══════════════════════════════════════════════════════════════════════════

class TestMigrateTableAdd:
    def test_adds_new_column(self, tracker):
        conn = MagicMock()
        cur = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        # information_schema returns two existing columns
        cur.fetchall.return_value = [("m_id", "int4"), ("m_name", "locale_text")]

        inferred = {
            "m_id": "integer",
            "m_name": "locale_text",
            "m_newcol": "text",
        }
        _migrate_table(conn, inferred, tracker)

        # Should execute ALTER TABLE ADD COLUMN m_newcol text
        add_calls = [
            c for c in cur.execute.call_args_list
            if "ALTER TABLE" in c[0][0]
        ]
        assert len(add_calls) == 1
        assert "ADD COLUMN m_newcol text" in add_calls[0][0][0]


class TestMigrateTableTypeChange:
    def test_type_change_fatal(self, tracker):
        conn = MagicMock()
        cur = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        cur.fetchall.return_value = [("m_id", "int4"), ("m_name", "text")]

        inferred = {"m_id": "integer", "m_name": "locale_text"}
        with pytest.raises(_Fatal):
            _migrate_table(conn, inferred, tracker)


class TestMigrateTableRemove:
    def test_removed_column_warns(self, tracker):
        conn = MagicMock()
        cur = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        cur.fetchall.return_value = [("m_id", "int4"), ("m_oldcol", "text")]

        inferred = {"m_id": "integer"}
        _migrate_table(conn, inferred, tracker)

        # Should NOT execute any ALTER TABLE
        add_calls = [
            c for c in cur.execute.call_args_list
            if "ALTER TABLE" in c[0][0]
        ]
        assert len(add_calls) == 0


class TestMigrateTableNoChange:
    def test_no_ddl_when_identical(self, tracker):
        conn = MagicMock()
        cur = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        cur.fetchall.return_value = [("m_id", "int4"), ("m_name", "locale_text")]

        inferred = {"m_id": "integer", "m_name": "locale_text"}
        _migrate_table(conn, inferred, tracker)

        add_calls = [
            c for c in cur.execute.call_args_list
            if "ALTER TABLE" in c[0][0]
        ]
        assert len(add_calls) == 0


# ══════════════════════════════════════════════════════════════════════════
# _ensure_indexes
# ══════════════════════════════════════════════════════════════════════════

class TestEnsureIndexes:
    def test_creates_both_indexes(self, tracker):
        conn = MagicMock()
        cur = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur

        _ensure_indexes(conn, tracker)

        calls = [c[0][0] for c in cur.execute.call_args_list]
        assert any("idx_card_asset_data_name_zhcn_trgm" in c for c in calls)
        assert any("idx_card_asset_data_name_enus_trgm" in c for c in calls)

    def test_index_error_fatal(self, tracker):
        import psycopg2
        conn = MagicMock()
        cur = MagicMock()
        cur.execute.side_effect = psycopg2.Error("mock error")
        conn.cursor.return_value.__enter__.return_value = cur

        with pytest.raises(_Fatal):
            _ensure_indexes(conn, tracker)


# ══════════════════════════════════════════════════════════════════════════
# _clean_card
# ══════════════════════════════════════════════════════════════════════════

class TestCleanCard:
    def test_locale_field_expanded(self, tracker):
        loc_values = ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n"]
        rec = {"m_name": {"m_locValues": loc_values, "m_locId": 1}}
        result = _clean_card(rec, {}, tracker)
        assert isinstance(result["m_name"], dict)
        assert result["m_name"]["enUS"] == "a"
        assert result["m_name"]["zhCN"] == "m"

    def test_locale_field_wrong_length_fatal(self, tracker):
        rec = {"m_name": {"m_locValues": ["a", "b"], "m_locId": 1}}
        with pytest.raises(_Fatal):
            _clean_card(rec, {}, tracker)

    def test_event_field_converted(self, tracker):
        rec = {"m_craftingEvent": 5}
        event_map = {5: "always"}
        result = _clean_card(rec, event_map, tracker)
        assert result["m_craftingEvent"] == "always"

    def test_event_field_not_in_map(self, tracker):
        rec = {"m_craftingEvent": 999}
        result = _clean_card(rec, {}, tracker)
        assert result["m_craftingEvent"].startswith("!UNKNOWN:")

    def test_bool_passed_through(self, tracker):
        rec = {"m_quest": True, "m_name": {"m_locValues": [""] * 14, "m_locId": 0}}
        result = _clean_card(rec, {}, tracker)
        assert result["m_quest"] is True

    def test_integer_passed_through(self, tracker):
        rec = {"m_ID": 42}
        result = _clean_card(rec, {}, tracker)
        assert result["m_ID"] == 42

    def test_string_passed_through(self, tracker):
        rec = {"m_noteMiniGuid": "HERO_01"}
        result = _clean_card(rec, {}, tracker)
        assert result["m_noteMiniGuid"] == "HERO_01"

    def test_event_field_not_int_passed_through(self, tracker):
        rec = {"m_craftingEvent": "already_string"}
        result = _clean_card(rec, {}, tracker)
        assert result["m_craftingEvent"] == "already_string"
