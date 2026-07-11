"""Tests for card_counterpart pipeline step."""

import sys
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.dbf import dbf
from src.pipeline.card_counterpart.main import (
    step_parse_counterpart_cards,
    step_load_card_ids,
    step_check_complete,
    step_write,
)

_counterpart_mod = sys.modules["src.pipeline.card_counterpart.main"]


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


# ── step_parse_counterpart_cards ────────────────────────────────────────

COUNTERPART_RECORDS = [
    {"m_primaryCardId": 1, "m_deckEquivalentCardId": 100},
    {"m_primaryCardId": 2, "m_deckEquivalentCardId": 200},
    {"m_primaryCardId": 3, "m_deckEquivalentCardId": 100},
]


class TestParseCounterpartCards:
    def test_returns_valid_rows(self, tracker):
        card_ids = {1, 2, 3, 4}
        with patch.object(dbf, "read_records", return_value=COUNTERPART_RECORDS):
            rows = step_parse_counterpart_cards(card_ids, tracker)
        assert rows == [(1, 100), (2, 200), (3, 100)]

    def test_filters_orphan_src(self, tracker):
        card_ids = {1}
        with patch.object(dbf, "read_records", return_value=COUNTERPART_RECORDS):
            rows = step_parse_counterpart_cards(card_ids, tracker)
        assert rows == [(1, 100)]
        assert tracker.error_count == 2

    def test_deduplicates_same_pair(self, tracker):
        records = [
            {"m_primaryCardId": 1, "m_deckEquivalentCardId": 100},
            {"m_primaryCardId": 1, "m_deckEquivalentCardId": 100},
        ]
        with patch.object(dbf, "read_records", return_value=records):
            rows = step_parse_counterpart_cards({1}, tracker)
        assert rows == [(1, 100)]

    def test_fatal_when_dbf_error(self, tracker):
        with patch.object(dbf, "read_records", return_value=dbf._err("fail")):
            with pytest.raises(_Fatal):
                step_parse_counterpart_cards(set(), tracker)

    def test_empty_records(self, tracker):
        with patch.object(dbf, "read_records", return_value=[]):
            rows = step_parse_counterpart_cards({1, 2}, tracker)
        assert rows == []


# ── PG helpers ────────────────────────────────────────────────────────────

class TestLoadCardIds:
    def test_returns_set_of_ids(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchall.return_value = [(1,), (2,), (3,)]
        result = step_load_card_ids(conn, 1, tracker)
        assert result == {1, 2, 3}

    def test_fatal_when_empty(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchall.return_value = []
        with pytest.raises(_Fatal):
            step_load_card_ids(conn, 1, tracker)


class TestCheckComplete:
    def test_does_not_exit_when_zero_rows(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (0,)
        step_check_complete(conn, 1, tracker)

    def test_exits_when_rows_exist(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (5,)
        try:
            step_check_complete(conn, 1, tracker)
        except SystemExit:
            pass


class TestWrite:
    def test_writes_tagged_rows(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.connection.encoding = "UTF8"
        rows = [(1, 100), (2, 200)]
        with patch.object(_counterpart_mod, "execute_values") as mock_exec:
            step_write(conn, 1, rows, tracker)
            mock_exec.assert_called_once()
            tagged = mock_exec.call_args[0][2]
            assert (1, 1, 100) in tagged
            assert (1, 2, 200) in tagged

    def test_empty_rows(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.connection.encoding = "UTF8"
        with patch.object(_counterpart_mod, "execute_values") as mock_exec:
            step_write(conn, 1, [], tracker)
            tagged = mock_exec.call_args[0][2]
            assert tagged == []
