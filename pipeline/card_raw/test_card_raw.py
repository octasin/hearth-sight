"""Tests for card_raw pipeline step — cleaning, locale, set timing."""

import sys
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.dbf import dbf
from src.pipeline.card_raw.main import (
    extract_guid,
    locale_text,
    to_jsonb,
    step_parse_cards,
)
from src.pipeline.card_raw._clean import (
    clean_card,
    expand_locale,
    convert_event,
    resolve_set_id,
    step_parse_set_timing,
    LOCALES,
)


@pytest.fixture
def tracker():
    import logging
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    t = ErrorTracker(logger)
    t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
    return t


class _Fatal(Exception):
    pass


# ── clean_card ───────────────────────────────────────────────────────────

class TestCleanCard:
    def test_passthrough_plain_values(self, tracker):
        rec = {"m_ID": 1, "m_changeVersion": 42}
        result = clean_card(rec, {}, tracker)
        assert result["m_ID"] == 1
        assert result["m_changeVersion"] == 42

    def test_expands_locale_field(self, tracker):
        loc_values = [f"v{i}" for i in range(14)]
        rec = {"m_name": {"m_locValues": loc_values, "m_locId": 123}}
        result = clean_card(rec, {}, tracker)
        assert isinstance(result["m_name"], dict)
        for loc in LOCALES:
            assert loc in result["m_name"]

    def test_converts_event_int(self, tracker):
        rec = {"m_gameplayEvent": 5}
        event_map = {5: "ev_name"}
        result = clean_card(rec, event_map, tracker)
        assert result["m_gameplayEvent"] == "ev_name"

    def test_event_not_in_map_keeps_value(self, tracker):
        rec = {"m_gameplayEvent": 99}
        result = clean_card(rec, {}, tracker)
        assert result["m_gameplayEvent"] == "!UNKNOWN:99"
        assert tracker.error_count == 1

    def test_non_event_int_not_converted(self, tracker):
        rec = {"m_ID": 42}
        result = clean_card(rec, {}, tracker)
        assert result["m_ID"] == 42


# ── expand_locale ────────────────────────────────────────────────────────

class TestExpandLocale:
    def test_creates_dict(self, tracker):
        values = [f"v{i}" for i in range(14)]
        field = {"m_locValues": values, "m_locId": 1}
        result = expand_locale(field, tracker)
        assert result == dict(zip(LOCALES, values))

    def test_wrong_length_fatal(self, tracker):
        field = {"m_locValues": [1, 2, 3], "m_locId": 1}
        with pytest.raises(_Fatal):
            expand_locale(field, tracker)


# ── convert_event ────────────────────────────────────────────────────────

class TestConvertEvent:
    def test_returns_event_name(self, tracker):
        assert convert_event(5, {5: "e_name"}, tracker) == "e_name"

    def test_unknown_event_logs_error(self, tracker):
        result = convert_event(99, {}, tracker)
        assert result == "!UNKNOWN:99"
        assert tracker.error_count == 1


# ── extract_guid ────────────────────────────────────────────────────────

class TestExtractGuid:
    def test_returns_string(self):
        assert extract_guid({"m_noteMiniGuid": "abc123"}) == "abc123"

    def test_none_returns_none(self):
        assert extract_guid({"m_noteMiniGuid": None}) is None

    def test_empty_string_returns_none(self):
        assert extract_guid({"m_noteMiniGuid": ""}) is None

    def test_missing_key_returns_none(self):
        assert extract_guid({"m_ID": 1}) is None


# ── locale_text ──────────────────────────────────────────────────────────

class TestLocaleText:
    def test_extracts_locale_value(self):
        field = {"enUS": "Hello", "zhCN": "你好"}
        assert locale_text({"m_name": field}, "m_name", "zhCN") == "你好"

    def test_missing_locale_returns_empty(self):
        assert locale_text({"m_name": {"enUS": "Hello"}}, "m_name", "zhCN") == ""

    def test_non_dict_returns_empty(self):
        assert locale_text({"m_name": "plain"}, "m_name", "zhCN") == ""


# ── to_jsonb ─────────────────────────────────────────────────────────────

class TestToJsonb:
    def test_serializes_card(self):
        import json
        card = {"m_ID": 1, "m_name": "test"}
        result = to_jsonb(card)
        assert json.loads(result) == card


# ── resolve_set_id ───────────────────────────────────────────────────────

class TestResolveSetId:
    def test_always_priority(self, tracker):
        entries = [(5, 100), (10, 200)]
        event_map = {5: "always", 10: "post_set_rotation_2026"}
        sid = resolve_set_id(1, entries, event_map, {1}, tracker)
        assert sid == 100

    def test_post_first_wins(self, tracker):
        entries = [(5, 100)]
        event_map = {5: "post_set_rotation_2026"}
        sid = resolve_set_id(1, entries, event_map, {1}, tracker)
        assert sid == 100

    def test_pre_discarded(self, tracker):
        entries = [(5, 100)]
        event_map = {5: "pre_set_rotation_2025"}
        sid = resolve_set_id(1, entries, event_map, {1}, tracker)
        assert sid is None

    def test_orphan_card_id(self, tracker):
        sid = resolve_set_id(99, [(5, 100)], {5: "always"}, {1}, tracker)
        assert sid is None
        assert tracker.error_count == 1

    def test_unknown_event_type(self, tracker):
        sid = resolve_set_id(1, [(5, 100)], {5: "weird_event"}, {1}, tracker)
        assert sid is None
        assert tracker.error_count >= 1


# ── step_parse_set_timing ───────────────────────────────────────────────

class TestParseSetTiming:
    def test_returns_set_map(self, tracker):
        records = [
            {"m_cardId": 1, "m_eventTimingEvent": 5, "m_cardSetId": 100},
            {"m_cardId": 2, "m_eventTimingEvent": 10, "m_cardSetId": 200},
        ]
        with patch.object(dbf, "read_records", return_value=records):
            result = step_parse_set_timing(
                {1, 2}, {5: "always", 10: "always"}, tracker)
        assert result == {1: 100, 2: 200}

    def test_dbf_error_returns_empty(self, tracker):
        with patch.object(dbf, "read_records", return_value=dbf._err("fail")):
            result = step_parse_set_timing(set(), {}, tracker)
        assert result == {}
        assert tracker.error_count == 1


# ── step_parse_cards ─────────────────────────────────────────────────────

class TestParseCards:
    def test_cleans_each_record(self, tracker):
        records = [
            {"m_ID": 1, "m_changeVersion": 10},
            {"m_ID": 2, "m_changeVersion": 20},
        ]
        with patch.object(dbf, "read_records", return_value=records):
            cards = step_parse_cards({"event": "name"}, tracker)
        assert len(cards) == 2
        assert cards[0]["m_ID"] == 1

    def test_fatal_when_dbf_error(self, tracker):
        with patch.object(dbf, "read_records", return_value=dbf._err("fail")):
            with pytest.raises(_Fatal):
                step_parse_cards({}, tracker)
