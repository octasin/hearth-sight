"""Tests for card_raw pipeline — cleaning and CARD parsing."""

from unittest.mock import patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.dbf import dbf
from src.pipeline.card_raw.main import step_parse_cards
from src.pipeline.card_raw._clean import (
    clean_card,
    expand_locale,
    convert_event,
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


# ── step_parse_cards ─────────────────────────────────────────────────────

class TestParseCards:
    def test_cleans_each_record(self, tracker):
        loc_values = [f"v{i}" for i in range(14)]
        records = [
            {"m_ID": 1, "m_changeVersion": 10},
            {"m_ID": 2,
             "m_name": {"m_locValues": loc_values, "m_locId": 0},
             "m_gameplayEvent": 5},
        ]
        with patch.object(dbf, "read_records", return_value=records):
            cards = step_parse_cards({5: "always"}, tracker)
        assert len(cards) == 2
        assert cards[0]["m_ID"] == 1
        # Verify locale expansion happened
        assert isinstance(cards[1]["m_name"], dict)
        assert cards[1]["m_name"]["enUS"] == "v0"
        # Verify event conversion happened
        assert cards[1]["m_gameplayEvent"] == "always"

    def test_fatal_when_dbf_error(self, tracker):
        with patch.object(dbf, "read_records", return_value=dbf._err("fail")):
            with pytest.raises(_Fatal):
                step_parse_cards({}, tracker)
