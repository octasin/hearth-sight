"""Tests for keyword_text pipeline steps."""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.pipeline.keyword_text.main import (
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


# ── minimal dbf records for step_write ────────────────────────────────────

def _make_record(tag_id=1, name="GLOBAL_KEYWORD_TAUNT", text="", ref_text="",
                 note_desc="", sort_order=1):
    return {
        "m_tagId": tag_id,
        "m_name": name,
        "m_text": text,
        "m_refText": ref_text,
        "m_noteDesc": note_desc,
        "m_tooltipInitOrder": sort_order,
    }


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
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (1,)
        records = [_make_record(1)]
        global_txts = {"zhCN": {"GLOBAL_KEYWORD_TAUNT": "嘲讽"}}

        with patch("src.pipeline.keyword_text.main.build_locale_text",
                   return_value="MOCK_LT"):
            with patch("src.pipeline.keyword_text.main._pg_escape",
                       side_effect=lambda s: f"'{s}'"):
                step_write(conn, records, global_txts, tracker)

        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.execute.assert_any_call("TRUNCATE keyword_text")
        insert_sql = cursor.execute.call_args_list[1][0][0]
        assert "INSERT INTO keyword_text" in insert_sql
        conn.commit.assert_called_once()

    def test_empty_records_fatal(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (0,)

        with patch("src.pipeline.keyword_text.main.build_locale_text",
                   return_value="MOCK_LT"):
            with patch("src.pipeline.keyword_text.main._pg_escape",
                       side_effect=lambda s: f"'{s}'"):
                with pytest.raises(_Fatal):
                    step_write(conn, [], {}, tracker)

    def test_db_error_rollback(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.execute.side_effect = \
            Exception("db error")

        with patch("src.pipeline.keyword_text.main.build_locale_text",
                   return_value="MOCK_LT"):
            with patch("src.pipeline.keyword_text.main._pg_escape",
                       side_effect=lambda s: f"'{s}'"):
                with pytest.raises(Exception, match="db error"):
                    step_write(conn, [_make_record(1)], {}, tracker)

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
        assert cursor.execute.call_args[0][1] == ("keyword_text", "v1", "abc")
        conn.commit.assert_called_once()
