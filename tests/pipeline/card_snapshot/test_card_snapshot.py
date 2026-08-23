"""意图源: docs/specs/pipeline/card_snapshot/spec.md（四表读取/fatal 场景/JSONB 构造规则/幂等写入）。

card_set 零行为 warn 非 fatal——spec 已按裁决对齐代码（decision
2026-08-23-card-set-two-transactions / 2026-08-23-assumption-register，
断裂信号与等级见 notes/game-assumptions.md A1）。
"""

import json
from collections import namedtuple
from unittest.mock import MagicMock, patch

import pytest

from src.infra.locale_text import LOCALES
from src.pipeline.card_snapshot.main import (
    _lc_to_dict,
    step_check_complete,
    step_connect,
    step_ensure_partition,
    step_get_version,
    step_read_cad,
    step_read_set,
    step_read_tags,
    step_read_text,
    step_write,
)

Loc = namedtuple("locale_text", LOCALES)


def _conn(cur=None):
    conn = MagicMock()
    if cur is not None:
        conn.cursor.return_value.__enter__.return_value = cur
    return conn


# --- _lc_to_dict（spec 步骤 9：locale_text → {locale: text}） ---


def test_lc_to_dict_none_returns_empty():
    assert _lc_to_dict(None) == {}


def test_lc_to_dict_plain_value_passthrough():
    assert _lc_to_dict("hello") == "hello"


def test_lc_to_dict_namedtuple_to_locale_dict():
    val = Loc(*([""] * 14))
    result = _lc_to_dict(val)
    assert isinstance(result, dict)
    assert result["enUS"] == ""


# --- step_connect（spec 步骤 1） ---


def test_connect_creates_partitioned_table(tracker):
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value

    with patch("src.pipeline.card_snapshot.main.get_pg_connection_with_retry", return_value=conn), \
         patch("src.pipeline.card_snapshot.main.register_types"):
        assert step_connect(tracker) is conn

    ddl = [c[0][0] for c in cur.execute.call_args_list if "CREATE TABLE" in str(c[0][0])]
    assert len(ddl) == 1
    assert "PARTITION BY LIST (version_id)" in ddl[0]
    assert "PRIMARY KEY (version_id, m_id)" in ddl[0]


def test_connect_fatal_on_pg_failure(tracker):
    import psycopg2
    with patch("src.pipeline.card_snapshot.main.get_pg_connection_with_retry",
               side_effect=psycopg2.Error("fail")):
        with pytest.raises(SystemExit):
            step_connect(tracker)


# --- step_get_version（spec 步骤 2：version 空 → fatal） ---


def test_get_version_returns_latest_id(tracker):
    cur = MagicMock()
    cur.fetchone.return_value = (320,)
    assert step_get_version(_conn(cur), tracker) == 320


def test_get_version_fatal_when_table_empty(tracker):
    cur = MagicMock()
    cur.fetchone.return_value = None
    with pytest.raises(SystemExit):
        step_get_version(_conn(cur), tracker)


# --- step_check_complete（spec 步骤 3：已有数据 → 幂等跳过） ---


def test_check_complete_zero_continues(tracker):
    conn = _conn()
    conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (0,)
    step_check_complete(conn, 320, tracker)
    conn.close.assert_not_called()


def test_check_complete_existing_exits_and_closes(tracker):
    conn = _conn()
    conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (10,)
    with pytest.raises(SystemExit):
        step_check_complete(conn, 320, tracker)
    conn.close.assert_called_once()


# --- step_ensure_partition（spec 步骤 4） ---


def test_ensure_partition_ddl(tracker):
    cur = MagicMock()
    step_ensure_partition(_conn(cur), 320, tracker)
    ddl = cur.execute.call_args[0][0]
    assert "CREATE TABLE IF NOT EXISTS card_snapshot_v320" in ddl
    assert "PARTITION OF card_snapshot FOR VALUES IN (320)" in ddl


# --- step_read_cad（spec 步骤 5：动态列名，零行 fatal） ---


def test_read_cad_returns_rows_and_colnames(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = [(1, "data")]
    cur.description = [("m_id",), ("m_name",)]
    rows, colnames = step_read_cad(_conn(cur), 320, tracker)
    assert rows == [(1, "data")]
    assert colnames == ["m_id", "m_name"]


def test_read_cad_fatal_when_empty(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = []
    cur.description = []
    with pytest.raises(SystemExit):
        step_read_cad(_conn(cur), 320, tracker)


# --- step_read_set（spec 步骤 8；零行为 warn 非 fatal——分歧见文件头） ---


def test_read_set_maps_valid_mids_only(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = [(7, 5), (999, 6)]  # 999 不在 cad → 忽略
    result = step_read_set(_conn(cur), 320, [(320, 7)], ["version_id", "m_id"], tracker)
    assert result == {7: 5}


def test_read_set_empty_warns_not_fatal(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = []
    conn = _conn(cur)
    with patch.object(tracker, "warn") as warn_mock:
        result = step_read_set(conn, 320, [(320, 7)], ["version_id", "m_id"], tracker)
    assert result == {}
    assert tracker.error_count == 0  # warn 不计入 error
    warn_mock.assert_called_once()  # 级别钉住：是 warn 不是静默


# --- step_read_tags（spec 步骤 6：按卡分组，零行 fatal） ---


def test_read_tags_groups_by_card_with_str_keys(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = [(1, 185, 4), (1, 199, 1), (2, 185, 3)]
    result = step_read_tags(_conn(cur), 320, [(320, 1), (320, 2)], ["version_id", "m_id"], tracker)
    assert result == {1: {"185": 4, "199": 1}, 2: {"185": 3}}


def test_read_tags_filters_orphans(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = [(1, 185, 4), (999, 199, 1)]
    result = step_read_tags(_conn(cur), 320, [(320, 1)], ["version_id", "m_id"], tracker)
    assert result == {1: {"185": 4}}


def test_read_tags_fatal_when_empty(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = []
    with pytest.raises(SystemExit):
        step_read_tags(_conn(cur), 320, [(320, 1)], ["version_id", "m_id"], tracker)


# --- step_read_text（spec 步骤 7：locale_text 转 dict，零行 fatal） ---


def test_read_text_indexes_by_card(tracker):
    cur = MagicMock()
    empty = Loc(*([""] * 14))
    cur.fetchall.return_value = [(1, 0, empty, empty, empty, empty)]
    result = step_read_text(_conn(cur), 320, tracker)
    assert result[1]["text_builder_type"] == 0
    assert result[1]["raw_text"]["enUS"] == ""


def test_read_text_fatal_when_empty(tracker):
    cur = MagicMock()
    cur.fetchall.return_value = []
    with pytest.raises(SystemExit):
        step_read_text(_conn(cur), 320, tracker)


# --- step_write（spec 步骤 9 构造规则 + 步骤 10 幂等写入） ---


def test_write_builds_jsonb_per_spec_rules(tracker):
    conn = _conn()
    name_lt = Loc(*(["Fire" if loc == "enUS" else "" for loc in LOCALES]))
    cad_rows = [(320, 7, name_lt, None)]  # version_id, m_id, m_name, m_note=None
    cad_colnames = ["version_id", "m_id", "m_name", "m_note"]
    tags_by_card = {7: {"185": 4}}
    set_by_card = {7: 5}
    text_by_card = {}  # 该卡无 text → null

    with patch("src.pipeline.card_snapshot.main.execute_values") as mock_ev:
        step_write(conn, 320, cad_rows, cad_colnames, set_by_card, tags_by_card, text_by_card, tracker)

    sql = mock_ev.call_args[0][1]
    assert "INSERT INTO card_snapshot" in sql
    assert "ON CONFLICT DO NOTHING" in sql
    version_id, m_id, data_str = mock_ev.call_args[0][2][0]
    assert (version_id, m_id) == (320, 7)
    data = json.loads(data_str)
    assert data["card"]["m_name"] == {"enUS": "Fire"} | {loc: "" for loc in LOCALES if loc != "enUS"}
    assert "version_id" not in data["card"]             # version_id 不进 card_dict
    assert "m_note" not in data["card"]                 # None 值丢弃
    assert data["tags"] == {"185": 4}
    assert data["set_id"] == 5
    assert data["text"] is None                          # 边界：无 text 的卡
    conn.commit.assert_called_once()


def test_write_rolls_back_and_reraises_on_error(tracker):
    conn = _conn()
    with patch("src.pipeline.card_snapshot.main.execute_values", side_effect=RuntimeError("write fail")):
        with pytest.raises(RuntimeError, match="write fail"):
            step_write(conn, 320, [(320, 7)], ["version_id", "m_id"], {}, {}, {}, tracker)
    conn.rollback.assert_called_once()
