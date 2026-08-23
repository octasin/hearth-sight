"""意图源: docs/specs/pipeline/card_counterpart/spec.md（孤儿检测/去重/TRUNCATE 重写/meta/fatal 场景）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.dbf import dbf
from src.pipeline.card_counterpart.main import (
    step_check_version,
    step_get_version,
    step_load_card_ids,
    step_parse_counterpart_cards,
    step_write,
    step_write_meta,
)


def _conn():
    return MagicMock()


def _cursor(conn):
    return conn.cursor.return_value.__enter__.return_value


COUNTERPART_RECORDS = [
    {"m_primaryCardId": 1, "m_deckEquivalentCardId": 100},
    {"m_primaryCardId": 2, "m_deckEquivalentCardId": 200},
    {"m_primaryCardId": 3, "m_deckEquivalentCardId": 100},
]


# --- step_get_version（spec 步骤 1：version 空 → fatal） ---


def test_get_version_returns_latest_row(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (7, "36.0.0.245258", "abc")
    assert step_get_version(conn, tracker) == (7, "36.0.0.245258", "abc")


def test_get_version_fatal_when_table_empty(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = None
    with pytest.raises(SystemExit):
        step_get_version(conn, tracker)


# --- step_check_version（spec 步骤 2：首跑/匹配/不匹配） ---


def test_check_version_first_run_returns_false(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = None
    assert step_check_version(conn, "v1", "abc", tracker) is False


def test_check_version_match_returns_true(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = ("v1", "abc")
    assert step_check_version(conn, "v1", "abc", tracker) is True


def test_check_version_name_mismatch_returns_false(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = ("v1", "abc")
    assert step_check_version(conn, "v2", "abc", tracker) is False


def test_check_version_hash_mismatch_returns_false(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = ("v1", "abc")
    assert step_check_version(conn, "v1", "xyz", tracker) is False


# --- step_load_card_ids（spec 步骤 3：card_asset_data 空 → fatal） ---


def test_load_card_ids_returns_set(tracker):
    conn = _conn()
    _cursor(conn).fetchall.return_value = [(1,), (2,), (3,)]
    assert step_load_card_ids(conn, 7, tracker) == {1, 2, 3}


def test_load_card_ids_fatal_when_empty(tracker):
    conn = _conn()
    _cursor(conn).fetchall.return_value = []
    with pytest.raises(SystemExit):
        step_load_card_ids(conn, 7, tracker)


# --- step_parse_counterpart_cards（spec 步骤 4：孤儿 error + 去重） ---


def test_parse_returns_valid_rows(tracker):
    with patch.object(dbf, "read_records", return_value=COUNTERPART_RECORDS):
        rows = step_parse_counterpart_cards({1, 2, 3, 4}, tracker)
    assert rows == [(1, 100), (2, 200), (3, 100)]


def test_parse_filters_orphan_src_with_error(tracker):
    with patch.object(dbf, "read_records", return_value=COUNTERPART_RECORDS):
        rows = step_parse_counterpart_cards({1}, tracker)
    assert rows == [(1, 100)]
    assert tracker.error_count == 2


def test_parse_deduplicates_same_pair(tracker):
    records = [
        {"m_primaryCardId": 1, "m_deckEquivalentCardId": 100},
        {"m_primaryCardId": 1, "m_deckEquivalentCardId": 100},
    ]
    with patch.object(dbf, "read_records", return_value=records):
        assert step_parse_counterpart_cards({1}, tracker) == [(1, 100)]


def test_parse_fatal_on_dbf_error(tracker):
    with patch.object(dbf, "read_records", return_value=dbf._err("asset missing")):
        with pytest.raises(SystemExit):
            step_parse_counterpart_cards(set(), tracker)


def test_parse_empty_records(tracker):
    with patch.object(dbf, "read_records", return_value=[]):
        assert step_parse_counterpart_cards({1, 2}, tracker) == []


# --- step_write（spec 步骤 5：TRUNCATE + INSERT） ---


def test_write_truncates_and_inserts(tracker):
    conn = _conn()
    rows = [(1, 100), (2, 200)]
    with patch("src.pipeline.card_counterpart.main.execute_values") as mock_ev:
        step_write(conn, rows, tracker)
    _cursor(conn).execute.assert_any_call("TRUNCATE card_counterpart")
    mock_ev.assert_called_once_with(
        _cursor(conn),
        "INSERT INTO card_counterpart (src_dbf_id, tgt_dbf_id) VALUES %s",
        rows,
    )
    conn.commit.assert_called_once()


def test_write_empty_rows_truncate_only(tracker):
    conn = _conn()
    with patch("src.pipeline.card_counterpart.main.execute_values") as mock_ev:
        step_write(conn, [], tracker)
    _cursor(conn).execute.assert_called_once_with("TRUNCATE card_counterpart")
    mock_ev.assert_not_called()


def test_write_rolls_back_and_reraises_on_db_error(tracker):
    conn = _conn()
    with patch("src.pipeline.card_counterpart.main.execute_values", side_effect=Exception("db error")):
        with pytest.raises(Exception, match="db error"):
            step_write(conn, [(1, 100)], tracker)
    conn.rollback.assert_called_once()


# --- step_write_meta（spec 步骤 6：ON CONFLICT upsert） ---


def test_write_meta_upserts_pipeline_meta(tracker):
    conn = _conn()
    step_write_meta(conn, "v1", "abc", tracker)
    sql, params = _cursor(conn).execute.call_args[0]
    assert "INSERT INTO pipeline_meta" in sql
    assert "ON CONFLICT (table_name) DO UPDATE" in sql
    assert params[:3] == ("card_counterpart", "v1", "abc")
    conn.commit.assert_called_once()
