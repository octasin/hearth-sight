"""意图源: docs/specs/pipeline/keyword_text/spec.md（GLOBAL_KEY 兜底构造/TRUNCATE 重写/meta/验证/fatal 与 error 场景）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.dbf import dbf
from src.infra.locale_text import LOCALES
from src.infra.strings import strings
from src.pipeline.keyword_text.main import (
    step_check_version,
    step_load_dbf,
    step_load_global_txts,
    step_write,
    step_write_meta,
)


def _conn():
    return MagicMock()


def _cursor(conn):
    return conn.cursor.return_value.__enter__.return_value


def _make_record(tag_id=1, name="GLOBAL_KEYWORD_TAUNT", text="GLOBAL_KEYWORD_TAUNT_TEXT",
                 ref_text="", note_desc="note", sort_order=1):
    return {
        "m_tagId": tag_id,
        "m_name": name,
        "m_text": text,
        "m_refText": ref_text,
        "m_noteDesc": note_desc,
        "m_tooltipInitOrder": sort_order,
    }


# --- step_check_version（spec 步骤 1：首跑/匹配/不匹配） ---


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


# --- step_load_dbf（spec 步骤 2：dbf 失败 → fatal） ---


def test_load_dbf_fatal_on_error(tracker):
    err = dbf._err("dbf.unity3d not found")
    with patch.object(dbf, "read_records", return_value=err):
        with pytest.raises(SystemExit):
            step_load_dbf(tracker)


# --- step_load_global_txts（spec 步骤 3：单 locale 失败 → error + 兜底空表） ---


def test_load_global_txts_degrades_failed_locale(tracker):
    good = {loc: {f"key-{loc}": f"val-{loc}"} for loc in LOCALES if loc != "deDE"}

    def fake_load(loc, name):
        if loc == "deDE":
            return strings._err("GLOBAL.txt missing")
        return good[loc]

    with patch.object(strings, "load", side_effect=fake_load):
        result = step_load_global_txts(tracker)

    assert result["deDE"] == {}
    assert result["enUS"] == {"key-enUS": "val-enUS"}
    assert tracker.error_count == 1


# --- step_write（spec 步骤 4 构造 + 步骤 5 TRUNCATE/INSERT + 步骤 7 验证） ---


def test_write_builds_rows_with_global_key_fallback(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (2,)  # COUNT(*) 验证
    zh = LOCALES.index("zhCN")
    en = LOCALES.index("enUS")
    global_txts = {loc: {} for loc in LOCALES}
    global_txts["zhCN"] = {"GLOBAL_KEYWORD_TAUNT": "嘲讽"}
    records = [
        _make_record(tag_id=1),  # zhCN 有翻译，enUS 落兜底
        _make_record(tag_id=2, name=""),  # 空 key → 各 locale ""
    ]

    with patch("src.pipeline.keyword_text.main.execute_values") as mock_ev,          patch.object(tracker, "warn") as warn_mock:
        step_write(conn, records, global_txts, tracker)

    warn_mock.assert_called()  # spec warn 场景：GLOBAL_KEY 查不到逐条告警
    _cursor(conn).execute.assert_any_call("TRUNCATE keyword_text")
    rows = mock_ev.call_args[0][2]
    assert len(rows) == 2
    tag_id, name_lt, _, _, note, sort_order = rows[0]
    assert tag_id == 1
    assert name_lt[zh] == "嘲讽"
    assert name_lt[en] == "GLOBAL_KEYWORD_TAUNT"  # 查不到 → 原文兜底
    assert note == "note"
    assert sort_order == 1
    assert all(v == "" for v in rows[1][1])  # 空 key 全空
    conn.commit.assert_called_once()


def test_write_fatal_when_table_empty_after_write(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (0,)

    with patch("src.pipeline.keyword_text.main.execute_values"):
        with pytest.raises(SystemExit):
            step_write(conn, [_make_record(1)], {loc: {} for loc in LOCALES}, tracker)


def test_write_rolls_back_and_reraises_on_db_error(tracker):
    conn = _conn()

    with patch("src.pipeline.keyword_text.main.execute_values",
               side_effect=Exception("db error")):
        with pytest.raises(Exception, match="db error"):
            step_write(conn, [_make_record(1)], {loc: {} for loc in LOCALES}, tracker)

    conn.rollback.assert_called_once()


# --- step_write_meta（spec 步骤 6：ON CONFLICT upsert） ---


def test_write_meta_upserts_pipeline_meta(tracker):
    conn = _conn()
    step_write_meta(conn, "v1", "abc", tracker)
    sql, params = _cursor(conn).execute.call_args[0]
    assert "INSERT INTO pipeline_meta" in sql
    assert "ON CONFLICT (table_name) DO UPDATE" in sql
    assert params[:3] == ("keyword_text", "v1", "abc")
    conn.commit.assert_called_once()
