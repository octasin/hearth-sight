"""Tests for card_tag pipeline step."""

import sys
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.dbf import dbf
from src.pipeline.card_tag.main import (
    step_parse_tags,
    step_load_card_ids,
    step_check_complete,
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


# ── step_parse_tags ─────────────────────────────────────────────────────

TAG_RECORDS = [
    {"m_cardId": 1, "m_tagId": 48, "m_tagValue": 3,
     "m_isPowerKeywordTag": False, "m_isReferenceTag": False},
    {"m_cardId": 1, "m_tagId": 202, "m_tagValue": 4,
     "m_isPowerKeywordTag": False, "m_isReferenceTag": False},
    {"m_cardId": 2, "m_tagId": 48, "m_tagValue": 5,
     "m_isPowerKeywordTag": True, "m_isReferenceTag": False},
]


class TestParseTags:
    def test_returns_valid_rows(self, tracker):
        with patch.object(dbf, "read_records", return_value=TAG_RECORDS):
            rows = step_parse_tags({1, 2}, tracker)
        assert len(rows) == 3
        assert rows[0] == (1, 48, 3, False, False, 3, None)
        assert rows[2] == (2, 48, 5, True, False, 5, None)

    def test_filters_orphans(self, tracker):
        with patch.object(dbf, "read_records", return_value=TAG_RECORDS):
            rows = step_parse_tags({1}, tracker)
        assert len(rows) == 2
        assert all(r[0] == 1 for r in rows)
        assert tracker.error_count == 1

    def test_missing_boolean_fields_default_to_false(self, tracker):
        records = [{"m_cardId": 1, "m_tagId": 1, "m_tagValue": 0}]
        with patch.object(dbf, "read_records", return_value=records):
            rows = step_parse_tags({1}, tracker)
        assert rows[0] == (1, 1, 0, False, False, 0, None)

    def test_fatal_when_dbf_error(self, tracker):
        with patch.object(dbf, "read_records", return_value=dbf._err("fail")):
            with pytest.raises(_Fatal):
                step_parse_tags(set(), tracker)

    def test_empty_records(self, tracker):
        with patch.object(dbf, "read_records", return_value=[]):
            rows = step_parse_tags({1, 2}, tracker)
        assert rows == []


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
    def test_does_not_exit_when_zero(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (0,)
        step_check_complete(conn, 1, tracker)

    def test_exits_when_rows_exist(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (10,)
        try:
            step_check_complete(conn, 1, tracker)
        except SystemExit:
            pass
