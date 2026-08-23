"""意图源: docs/specs/pipeline/set_registry/spec.md（行构造规则/EventMap 解析/UPSERT 不碰 is_wild·is_standard）。"""

from unittest.mock import MagicMock, patch

import pytest

import src.pipeline.set_registry.main as set_main
from src.infra.dbf import dbf
from src.infra.enum_extractor import enum_extractor
from src.pipeline.set_registry.main import (
    _SET_SQL,
    step_build,
    step_card_set,
    step_check_version,
    step_event_map,
    step_tag_card_set,
    step_write,
    step_write_meta,
)


def _conn():
    return MagicMock()


def _cursor(conn):
    return conn.cursor.return_value.__enter__.return_value


def _make_record(set_id=1, release_order=100, is_collectible=0,
                 is_expansion=0, craftable_when_wild=0,
                 set_filter_event=0, standard_event=0):
    return {
        "m_ID": set_id,
        "m_releaseOrder": release_order,
        "m_isCollectible": is_collectible,
        "m_isExpansionCardSet": is_expansion,
        "m_craftableWhenWild": craftable_when_wild,
        "m_setFilterEvent": set_filter_event,
        "m_standardEvent": standard_event,
    }


# --- step_check_version（spec 步骤 1） ---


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


# --- 数据源 wrapper（spec 步骤 3/4/5：CARD_SET fatal / EventMap error 降级 / 枚举 fatal） ---


def test_card_set_returns_records(tracker):
    records = [{"m_ID": 1}, {"m_ID": 2}]
    with patch.object(dbf, "read_records", return_value=records) as mock_read:
        assert step_card_set(tracker) == records
    mock_read.assert_called_once_with("CARD_SET")


def test_card_set_fatal_on_error(tracker):
    with patch.object(dbf, "read_records", return_value=dbf._err("asset missing")):
        with pytest.raises(SystemExit):
            step_card_set(tracker)


def test_event_map_success_returns_map(tracker):
    event_map = {10: "always", 20: "never"}
    with patch.object(dbf, "read_event_map", return_value=event_map):
        assert step_event_map(tracker) == event_map


def test_event_map_error_degrades_to_empty(tracker):
    with patch.object(dbf, "read_event_map", return_value=dbf._err("missing")):
        assert step_event_map(tracker) == {}
    assert tracker.error_count == 1


def test_tag_card_set_returns_enum_dict(tracker):
    enum = {1: "BASIC", 2: "EXPERT1"}
    with patch.object(enum_extractor, "extract", return_value=enum) as mock_extract:
        assert step_tag_card_set(tracker) == enum
    mock_extract.assert_called_once_with("TAG_CARD_SET")


def test_tag_card_set_fatal_on_error(tracker):
    with patch.object(enum_extractor, "extract", return_value=enum_extractor._err("crashed")):
        with pytest.raises(SystemExit):
            step_tag_card_set(tracker)


# --- step_build（spec 步骤 6 行构造：bool 转换 / m_ID 升序 / event 名解析） ---


def test_build_single_record_row_shape(tracker):
    rows = step_build([_make_record(set_id=1, release_order=100, is_collectible=1)],
                      {}, {1: "BASIC"}, tracker)
    assert rows == [(1, "BASIC", 100, True, False, False, "", "")]


def test_build_sorts_by_id_and_skips_invalid_ids(tracker):
    records = [
        _make_record(set_id=30),
        {"m_ID": None, "m_releaseOrder": 5},  # None id → 跳过
        _make_record(set_id=10),
        {"m_releaseOrder": 5},                 # 缺 id 键 → 跳过
    ]
    rows = step_build(records, {}, {10: "A", 30: "C"}, tracker)
    assert [r[0] for r in rows] == [10, 30]


def test_build_boolean_flags_conversion_and_defaults(tracker):
    on = _make_record(set_id=1, is_collectible=1, is_expansion=1, craftable_when_wild=1)
    off = {"m_ID": 2}  # 全缺 → bool False，release_order 0
    rows = step_build([on, off], {}, {1: "A", 2: "B"}, tracker)
    assert rows[0][3:6] == (True, True, True)
    assert rows[1][2] == 0
    assert rows[1][3:6] == (False, False, False)


def test_build_event_map_resolution(tracker):
    records = [
        _make_record(set_id=1, set_filter_event=10, standard_event=20),
        _make_record(set_id=2, set_filter_event=99),  # 99 不在 map → ""
    ]
    rows = step_build(records, {10: "always", 20: "pre_set_rotation_2026"}, {}, tracker)
    assert rows[0][6:] == ("always", "pre_set_rotation_2026")
    assert rows[1][6:] == ("", "")


def test_build_enum_name_lookup(tracker):
    rows = step_build([_make_record(set_id=1)], {}, {1: "ICECROWN"}, tracker)
    assert rows[0][1] == "ICECROWN"
    rows = step_build([_make_record(set_id=1)], {}, {}, tracker)
    assert rows[0][1] is None  # 枚举缺该 set → None


def test_build_empty_input(tracker):
    assert step_build([], {}, {}, tracker) == []


def test_build_realistic_records(tracker):
    records = [
        {"m_ID": 12, "m_releaseOrder": 1000, "m_isCollectible": 1,
         "m_isExpansionCardSet": 1, "m_craftableWhenWild": 1,
         "m_setFilterEvent": 0, "m_standardEvent": 10},
        {"m_ID": 2, "m_releaseOrder": 1, "m_isCollectible": 1,
         "m_isExpansionCardSet": 0, "m_craftableWhenWild": 0,
         "m_setFilterEvent": 0, "m_standardEvent": 10},
    ]
    rows = step_build(records, {10: "pre_set_rotation_2016"},
                      {2: "BASIC", 12: "FP1"}, tracker)
    assert rows == [
        (2, "BASIC", 1, True, False, False, "", "pre_set_rotation_2016"),
        (12, "FP1", 1000, True, True, True, "", "pre_set_rotation_2016"),
    ]


# --- step_write（spec 步骤 6 UPSERT：自动列覆盖，编辑器列不碰） ---


def test_write_upsert_excludes_editor_columns(tracker):
    conn = _conn()
    rows = [(1, "BASIC", 100, True, False, False, "", "")]

    with patch("psycopg2.extras.execute_values") as mock_ev:
        step_write(conn, rows, tracker)

    sql = mock_ev.call_args[0][1]
    assert "ON CONFLICT (set_id) DO UPDATE" in sql
    # is_wild / is_standard 由编辑器管理：既不在 INSERT 列也不在 UPDATE 集
    assert "is_wild" not in sql
    assert "is_standard" not in sql
    for col in ("enum_name", "release_order", "is_collectible",
                "is_expansion", "craftable_when_wild",
                "set_filter_event", "standard_event"):
        assert col in sql
    conn.commit.assert_called_once()


def test_write_rolls_back_and_reraises_on_db_error(tracker):
    conn = _conn()
    with patch("psycopg2.extras.execute_values", side_effect=Exception("db error")):
        with pytest.raises(Exception, match="db error"):
            step_write(conn, [], tracker)
    conn.rollback.assert_called_once()


# --- step_write_meta（spec 步骤 7） ---


def test_write_meta_upserts_pipeline_meta(tracker):
    conn = _conn()
    step_write_meta(conn, "v1", "abc", tracker)
    sql, params = _cursor(conn).execute.call_args[0]
    assert "INSERT INTO pipeline_meta" in sql
    assert "ON CONFLICT (table_name) DO UPDATE" in sql
    assert params[:3] == ("set_registry", "v1", "abc")
    conn.commit.assert_called_once()
