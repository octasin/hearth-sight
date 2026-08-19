"""Tests for card_related pipeline step."""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.dbf import dbf
from src.pipeline.card_related.main import (
    step_parse_related_cards,
    step_load_card_ids,
    step_check_version,
    step_write,
    step_write_meta,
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


# ── step_check_version ───────────────────────────────────────────────────

class TestCheckVersion:
    def test_first_run_returns_false(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = None
        assert not step_check_version(conn, "v1", "abc", tracker)

    def test_match_returns_true(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = ("v1", "abc")
        assert step_check_version(conn, "v1", "abc", tracker)

    def test_mismatched_version_returns_false(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = ("v1", "abc")
        assert not step_check_version(conn, "v2", "abc", tracker)

    def test_mismatched_hash_returns_false(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = ("v1", "abc")
        assert not step_check_version(conn, "v1", "xyz", tracker)


# ── step_write ────────────────────────────────────────────────────────────

class TestWrite:
    def test_writes_rows(self, tracker):
        conn = MagicMock()
        rows = [(1, 10), (2, 20)]
        with patch("src.pipeline.card_related.main.execute_values") as mock_ev:
            step_write(conn, rows, tracker)
        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.execute.assert_any_call("TRUNCATE card_related")
        mock_ev.assert_called_once_with(
            cursor,
            "INSERT INTO card_related (src_dbf_id, tgt_dbf_id) VALUES %s",
            rows,
        )
        conn.commit.assert_called_once()

    def test_empty_rows_truncate_only(self, tracker):
        conn = MagicMock()
        with patch("src.pipeline.card_related.main.execute_values") as mock_ev:
            step_write(conn, [], tracker)
        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.execute.assert_called_once_with("TRUNCATE card_related")
        mock_ev.assert_not_called()

    def test_db_error_rollback(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.execute.side_effect = [None, Exception("db error")]
        with patch("src.pipeline.card_related.main.execute_values") as mock_ev:
            mock_ev.side_effect = Exception("db error")
            with pytest.raises(Exception, match="db error"):
                step_write(conn, [(1, 10)], tracker)
        conn.rollback.assert_called_once()


# ── step_write_meta ───────────────────────────────────────────────────────

class TestWriteMeta:
    def test_upserts_and_commits(self, tracker):
        conn = MagicMock()
        step_write_meta(conn, "v1", "abc", tracker)
        cursor = conn.cursor.return_value.__enter__.return_value
        sql = cursor.execute.call_args[0][0]
        assert "INSERT INTO pipeline_meta" in sql
        assert "ON CONFLICT (table_name) DO UPDATE" in sql
        assert cursor.execute.call_args[0][1] == ("card_related", "v1", "abc")
        conn.commit.assert_called_once()
