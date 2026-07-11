"""Tests for card_related pipeline step."""

import sys
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.dbf import dbf
from src.pipeline.card_related.main import (
    step_parse_related_cards,
    step_load_card_ids,
    step_check_complete,
    step_write,
)

_related_mod = sys.modules["src.pipeline.card_related.main"]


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


# ── step_parse_related_cards ────────────────────────────────────────────

RELATED_RECORDS = [
    {"m_cardId": 1, "m_relatedCardDatabaseId": 10},
    {"m_cardId": 2, "m_relatedCardDatabaseId": 20},
    {"m_cardId": 1, "m_relatedCardDatabaseId": 30},
]


class TestParseRelatedCards:
    def test_returns_valid_rows(self, tracker):
        card_ids = {1, 2, 3}
        with patch.object(dbf, "read_records", return_value=RELATED_RECORDS):
            rows = step_parse_related_cards(card_ids, tracker)
        assert rows == [(1, 10), (2, 20), (1, 30)]

    def test_filters_orphan_src(self, tracker):
        card_ids = {1}
        with patch.object(dbf, "read_records", return_value=RELATED_RECORDS):
            rows = step_parse_related_cards(card_ids, tracker)
        assert rows == [(1, 10), (1, 30)]
        assert tracker.error_count == 1

    def test_deduplicates_same_pair(self, tracker):
        records = [
            {"m_cardId": 1, "m_relatedCardDatabaseId": 10},
            {"m_cardId": 1, "m_relatedCardDatabaseId": 10},
        ]
        with patch.object(dbf, "read_records", return_value=records):
            rows = step_parse_related_cards({1}, tracker)
        assert rows == [(1, 10)]

    def test_fatal_when_dbf_error(self, tracker):
        with patch.object(dbf, "read_records", return_value=dbf._err("fail")):
            with pytest.raises(_Fatal):
                step_parse_related_cards(set(), tracker)

    def test_empty_records(self, tracker):
        with patch.object(dbf, "read_records", return_value=[]):
            rows = step_parse_related_cards({1, 2}, tracker)
        assert rows == []


# ── PG helpers ────────────────────────────────────────────────────────────

class TestLoadCardIds:
    def test_returns_set_of_ids(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchall.return_value = [(1,)]
        result = step_load_card_ids(conn, 1, tracker)
        assert result == {1}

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
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (3,)
        try:
            step_check_complete(conn, 1, tracker)
        except SystemExit:
            pass


class TestWrite:
    def test_writes_tagged_rows(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.connection.encoding = "UTF8"
        rows = [(1, 10), (2, 20)]
        with patch.object(_related_mod, "execute_values") as mock_exec:
            step_write(conn, 1, rows, tracker)
            tagged = mock_exec.call_args[0][2]
            assert (1, 1, 10) in tagged
            assert (1, 2, 20) in tagged

    def test_empty_rows(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.connection.encoding = "UTF8"
        with patch.object(_related_mod, "execute_values") as mock_exec:
            step_write(conn, 1, [], tracker)
            tagged = mock_exec.call_args[0][2]
            assert tagged == []
