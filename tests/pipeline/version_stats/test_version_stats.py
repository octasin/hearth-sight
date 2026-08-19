"""Tests for version_stats pipeline step."""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.pipeline.version_stats.main import (
    step_check_version,
    step_find_missing_versions,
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


# ── step_find_missing_versions ────────────────────────────────────────────

class TestFindMissingVersions:
    def test_returns_missing_ids(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchall.return_value = [
            (1,), (2,), (3,),
        ]
        result = step_find_missing_versions(conn, tracker)
        assert result == [1, 2, 3]

    def test_returns_empty_when_all_present(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchall.return_value = []
        result = step_find_missing_versions(conn, tracker)
        assert result == []

    def test_query_uses_group_by_not_distinct(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchall.return_value = [
            (5,),
        ]
        step_find_missing_versions(conn, tracker)
        sql = conn.cursor.return_value.__enter__.return_value.execute.call_args[0][0]
        assert "GROUP BY cad.version_id" in sql
        assert "DISTINCT" not in sql.upper()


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
    def test_inserts_and_commits(self, tracker):
        conn = MagicMock()
        # first execute: INSERT, second: verify SELECT
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (35320,)

        step_write(conn, [1, 2], tracker)

        cursor = conn.cursor.return_value.__enter__.return_value
        assert cursor.execute.call_count == 2
        insert_sql = cursor.execute.call_args_list[0][0][0]
        assert "INSERT INTO version_stats" in insert_sql
        assert "GROUP BY cad.version_id" in insert_sql
        assert cursor.execute.call_args_list[0][0][1] == ([1, 2],)
        verify_sql = cursor.execute.call_args_list[1][0][0]
        assert "SELECT card_count FROM version_stats" in verify_sql
        conn.commit.assert_called_once()

    def test_fatal_when_no_row_for_current_version(self, tracker):
        conn = MagicMock()
        # INSERT succeeds, verify returns None
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = None

        with pytest.raises(_Fatal):
            step_write(conn, [1], tracker)

    def test_db_error_rollback(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.execute.side_effect = Exception("db error")

        with pytest.raises(Exception, match="db error"):
            step_write(conn, [1], tracker)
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
        assert cursor.execute.call_args[0][1] == ("version_stats", "v1", "abc")
        conn.commit.assert_called_once()
