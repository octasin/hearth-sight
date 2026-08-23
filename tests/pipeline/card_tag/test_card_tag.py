"""意图源: docs/specs/pipeline/card_tag/spec.md（value/ref_value 真值表/孤儿检测/分区写入/fatal 场景）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.dbf import dbf
from src.pipeline.card_tag.main import (
    step_check_complete,
    step_get_version,
    step_load_card_ids,
    step_parse_tags,
    step_write,
)


def _conn():
    return MagicMock()


def _cursor(conn):
    return conn.cursor.return_value.__enter__.return_value


def _record(card_id, tag_id, tag_value, is_pk=False, is_ref=False, **extra):
    rec = {"m_cardId": card_id, "m_tagId": tag_id, "m_tagValue": tag_value,
           "m_isPowerKeywordTag": is_pk, "m_isReferenceTag": is_ref}
    rec.update(extra)
    return rec


# --- step_parse_tags：value/ref_value 真值表（spec 表格，compute_tag_values 唯一规则的消费端） ---


def test_parse_tags_value_ref_truth_table(tracker):
    records = [
        _record(1, 48, 3, is_pk=False, is_ref=False),   # 非引用：value=原值，ref=None
        _record(1, 49, 4, is_pk=True, is_ref=True),     # 引用+关键字：value=原值，ref=原值
        _record(1, 50, 5, is_pk=False, is_ref=True),    # 纯引用：value=0，ref=原值
    ]
    with patch.object(dbf, "read_records", return_value=records):
        rows = step_parse_tags({1}, tracker)

    assert [(r[5], r[6]) for r in rows] == [(3, None), (4, 4), (0, 5)]
    assert rows[0] == (1, 48, 3, False, False, 3, None)


def test_parse_tags_missing_boolean_fields_default_false(tracker):
    records = [{"m_cardId": 1, "m_tagId": 1, "m_tagValue": 0}]
    with patch.object(dbf, "read_records", return_value=records):
        rows = step_parse_tags({1}, tracker)
    assert rows[0] == (1, 1, 0, False, False, 0, None)


def test_parse_tags_filters_orphans_with_error(tracker):
    records = [_record(1, 48, 3), _record(1, 202, 4), _record(2, 48, 5)]
    with patch.object(dbf, "read_records", return_value=records):
        rows = step_parse_tags({1}, tracker)
    assert len(rows) == 2
    assert all(r[0] == 1 for r in rows)
    assert tracker.error_count == 1


def test_parse_tags_fatal_on_dbf_error(tracker):
    with patch.object(dbf, "read_records", return_value=dbf._err("asset missing")):
        with pytest.raises(SystemExit):
            step_parse_tags(set(), tracker)


def test_parse_tags_empty_records(tracker):
    with patch.object(dbf, "read_records", return_value=[]):
        assert step_parse_tags({1}, tracker) == []


# --- step_get_version（spec 步骤 1：version 表空 → fatal） ---


def test_get_version_returns_latest_id(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (7,)
    assert step_get_version(conn, tracker) == 7


def test_get_version_fatal_when_table_empty(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = None
    with pytest.raises(SystemExit):
        step_get_version(conn, tracker)


# --- step_check_complete（spec 步骤 3：已有数据 → 跳过退出） ---


def test_check_complete_zero_count_continues(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (0,)
    step_check_complete(conn, 1, tracker)
    conn.close.assert_not_called()


def test_check_complete_existing_rows_exit_and_close(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (10,)
    with pytest.raises(SystemExit):
        step_check_complete(conn, 1, tracker)
    conn.close.assert_called_once()


# --- step_load_card_ids（spec 步骤 4：card_asset_data 空 → fatal） ---


def test_load_card_ids_returns_set(tracker):
    conn = _conn()
    _cursor(conn).fetchall.return_value = [(1,), (2,), (2,)]
    assert step_load_card_ids(conn, 1, tracker) == {1, 2}


def test_load_card_ids_fatal_when_empty(tracker):
    conn = _conn()
    _cursor(conn).fetchall.return_value = []
    with pytest.raises(SystemExit):
        step_load_card_ids(conn, 1, tracker)


# --- step_write（spec 步骤 2 分区 DDL + 步骤 6 批量写入） ---


def test_write_creates_partition_and_inserts_with_version_prefix(tracker):
    conn = _conn()
    rows = [(1, 48, 3, False, False, 3, None)]

    with patch("src.pipeline.card_tag.main.execute_values") as mock_ev:
        step_write(conn, 7, rows, tracker)

    calls = _cursor(conn).execute.call_args_list
    assert any("PARTITION OF card_tag FOR VALUES IN (7)" in c[0][0] for c in calls)
    insert_sql = mock_ev.call_args[0][1]
    assert "INSERT INTO card_tag" in insert_sql
    assert mock_ev.call_args[0][2] == [(7, 1, 48, 3, False, False, 3, None)]
    conn.commit.assert_called_once()


def test_write_rolls_back_and_reraises_on_db_error(tracker):
    conn = _conn()

    with patch("src.pipeline.card_tag.main.execute_values", side_effect=Exception("db error")):
        with pytest.raises(Exception, match="db error"):
            step_write(conn, 7, [(1, 48, 3, False, False, 3, None)], tracker)

    conn.rollback.assert_called_once()
