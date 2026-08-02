"""Tests for card_snapshot pipeline — DDL, partition creation, data reading, JSONB build."""

import logging
from unittest.mock import MagicMock, patch

import pytest

from src.infra.locale_text import LOCALES
from src.infra.logging import ErrorTracker
from src.pipeline.card_snapshot.main import (
    _lc_to_dict,
    step_connect,
    step_ensure_partition,
    step_read_cad,
    step_read_tags,
    step_read_text,
    step_write,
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


def _make_conn(cur_mock):
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur_mock
    return conn


# ══════════════════════════════════════════════════════════════════════════
# _lc_to_dict
# ══════════════════════════════════════════════════════════════════════════

class TestLcToDict:
    def test_none_returns_empty(self):
        assert _lc_to_dict(None) == {}

    def test_string_returns_unchanged(self):
        assert _lc_to_dict("hello") == "hello"

    def test_namedtuple_returns_dict(self):
        from collections import namedtuple
        Loc = namedtuple("locale_text", LOCALES)
        val = Loc(*([""] * 14))
        result = _lc_to_dict(val)
        assert isinstance(result, dict)
        assert result["enUS"] == ""


# ══════════════════════════════════════════════════════════════════════════
# step_connect — DDL
# ══════════════════════════════════════════════════════════════════════════

class TestStepConnect:
    def test_creates_table_with_partition(self, tracker):
        cur = MagicMock()
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur

        with patch("src.pipeline.card_snapshot.main.get_pg_connection_with_retry", return_value=conn), \
             patch("src.pipeline.card_snapshot.main.register_types"):
            result = step_connect(tracker)

        ddl_calls = [c[0][0] for c in cur.execute.call_args_list
                     if isinstance(c[0], tuple) and "CREATE TABLE" in str(c[0][0])]
        assert len(ddl_calls) == 1
        assert "PARTITION BY LIST (version_id)" in ddl_calls[0]
        assert "PRIMARY KEY (version_id, m_id)" in ddl_calls[0]
        assert result is conn

    def test_connection_failure_fatal(self, tracker):
        import psycopg2
        with patch("src.pipeline.card_snapshot.main.get_pg_connection_with_retry",
                   side_effect=psycopg2.Error("fail")):
            with pytest.raises(_Fatal):
                step_connect(tracker)


# ══════════════════════════════════════════════════════════════════════════
# step_ensure_partition
# ══════════════════════════════════════════════════════════════════════════

class TestStepEnsurePartition:
    def test_creates_partition(self, tracker):
        cur = MagicMock()
        conn = _make_conn(cur)

        step_ensure_partition(conn, 320, tracker)

        ddl = cur.execute.call_args[0][0]
        assert "CREATE TABLE IF NOT EXISTS card_snapshot_v320" in ddl
        assert "PARTITION OF card_snapshot" in ddl
        assert "FOR VALUES IN (320)" in ddl


# ══════════════════════════════════════════════════════════════════════════
# step_read_cad
# ══════════════════════════════════════════════════════════════════════════

class TestStepReadCad:
    def test_reads_and_returns_with_colnames(self, tracker):
        cur = MagicMock()
        cur.fetchall.return_value = [(1, "data")]
        cur.description = [("m_id",), ("m_name",)]

        rows, colnames = step_read_cad(_make_conn(cur), 1, tracker)
        assert rows == [(1, "data")]
        assert colnames == ["m_id", "m_name"]

    def test_no_rows_fatal(self, tracker):
        cur = MagicMock()
        cur.fetchall.return_value = []
        cur.description = []

        with pytest.raises(_Fatal):
            step_read_cad(_make_conn(cur), 1, tracker)


# ══════════════════════════════════════════════════════════════════════════
# step_read_tags
# ══════════════════════════════════════════════════════════════════════════

class TestStepReadTags:
    def test_groups_tags_by_card(self, tracker):
        cur = MagicMock()
        cur.fetchall.return_value = [(1, 185, 4), (1, 199, 1), (2, 185, 3)]

        cad_rows = [(1, {"m_ID": 1}), (2, {"m_ID": 2})]
        cad_colnames = ["m_id", "data"]

        result = step_read_tags(_make_conn(cur), 1, cad_rows, cad_colnames, tracker)
        assert result == {1: {"185": 4, "199": 1}, 2: {"185": 3}}

    def test_filters_orphan_tags(self, tracker):
        cur = MagicMock()
        cur.fetchall.return_value = [(1, 185, 4), (999, 199, 1)]  # 999 not in cad
        cad_rows = [(1, {"m_ID": 1})]
        cad_colnames = ["m_id", "data"]

        result = step_read_tags(_make_conn(cur), 1, cad_rows, cad_colnames, tracker)
        assert result == {1: {"185": 4}}
        assert 999 not in result

    def test_no_rows_fatal(self, tracker):
        cur = MagicMock()
        cur.fetchall.return_value = []
        cad_rows = [(1, {"m_ID": 1})]
        cad_colnames = ["m_id", "data"]

        with pytest.raises(_Fatal):
            step_read_tags(_make_conn(cur), 1, cad_rows, cad_colnames, tracker)


# ══════════════════════════════════════════════════════════════════════════
# step_read_text
# ══════════════════════════════════════════════════════════════════════════

class TestStepReadText:
    def test_reads_text_by_card(self, tracker):
        from collections import namedtuple
        Loc = namedtuple("locale_text", LOCALES)
        empty = Loc(*([""] * 14))

        cur = MagicMock()
        cur.fetchall.return_value = [(1, 0, empty, empty, empty, empty)]

        result = step_read_text(_make_conn(cur), 1, tracker)
        assert 1 in result
        assert result[1]["text_builder_type"] == 0
        assert result[1]["raw_text"]["enUS"] == ""

    def test_no_rows_fatal(self, tracker):
        cur = MagicMock()
        cur.fetchall.return_value = []

        with pytest.raises(_Fatal):
            step_read_text(_make_conn(cur), 1, tracker)


# ══════════════════════════════════════════════════════════════════════════
# step_write
# ══════════════════════════════════════════════════════════════════════════

class TestStepWrite:
    def test_builds_jsonb_and_inserts(self, tracker):
        conn = MagicMock()

        cad_rows = [(320, 7, 7, {"enUS": "Fire"})]
        cad_colnames = ["version_id", "m_id", "m_ID", "m_name"]
        set_by_card = {}
        tags_by_card = {7: {"185": 4}}
        text_by_card = {7: {"text_builder_type": 0, "raw_text": {}, "html_text": {}, "plain_text": {}, "export_text": {}}}

        with patch("src.pipeline.card_snapshot.main.execute_values") as mock_ev:
            step_write(conn, 320, cad_rows, cad_colnames, set_by_card, tags_by_card, text_by_card, tracker)

        mock_ev.assert_called_once()
        sql = mock_ev.call_args[0][1]
        args = mock_ev.call_args[0][2]
        assert "INSERT INTO card_snapshot" in sql
        assert "ON CONFLICT DO NOTHING" in sql
        assert len(args) == 1
        assert args[0][0] == 320  # version_id
        assert args[0][1] == 7    # m_id

    def test_rollback_on_error(self, tracker):
        conn = MagicMock()

        cad_rows = [(320, 7, 7)]
        cad_colnames = ["version_id", "m_id", "m_ID"]

        with patch("src.pipeline.card_snapshot.main.execute_values",
                   side_effect=RuntimeError("write fail")):
            with pytest.raises(RuntimeError):
                step_write(conn, 320, cad_rows, cad_colnames, {}, {}, {}, tracker)

        conn.rollback.assert_called()
