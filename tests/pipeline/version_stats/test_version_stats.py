"""意图源: docs/specs/pipeline/version_stats/spec.md（版本检测/发现缺失/GROUP BY 判据/增量写入/meta upsert/验证）。"""

from unittest.mock import ANY, MagicMock, patch

import pytest

from src.infra import logging as infra_logging
from src.pipeline.version_stats import main as vs_main
from src.pipeline.version_stats.main import (
    step_check_version,
    step_find_missing_versions,
    step_get_version,
    step_write,
    step_write_meta,
)


def _conn():
    return MagicMock()


def _cursor(conn):
    return conn.cursor.return_value.__enter__.return_value


# --- step_get_version（spec：version 表为空 → fatal） ---


def test_get_version_returns_latest_row(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = ("36.0.0.245258", "abc")

    assert step_get_version(conn, tracker) == ("36.0.0.245258", "abc")


def test_get_version_fatal_when_version_table_empty(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = None

    with pytest.raises(SystemExit):
        step_get_version(conn, tracker)


# --- step_check_version（spec 步骤 1：首跑/匹配/不匹配三分支） ---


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


# --- step_find_missing_versions（spec 步骤 2） ---


def test_find_missing_versions_returns_ids(tracker):
    conn = _conn()
    _cursor(conn).fetchall.return_value = [(1,), (2,), (3,)]
    assert step_find_missing_versions(conn, tracker) == [1, 2, 3]


def test_find_missing_versions_empty_when_all_present(tracker):
    conn = _conn()
    _cursor(conn).fetchall.return_value = []
    assert step_find_missing_versions(conn, tracker) == []


def test_find_missing_versions_uses_group_by(tracker):
    conn = _conn()
    _cursor(conn).fetchall.return_value = [(5,)]
    step_find_missing_versions(conn, tracker)
    sql = _cursor(conn).execute.call_args[0][0]
    # spec 明文：GROUP BY 而非 DISTINCT——按分区取行，避免跨分区排序
    assert "GROUP BY cad.version_id" in sql
    assert "DISTINCT" not in sql.upper()


# --- step_write（spec 步骤 3 增量写入 + 步骤 5 验证） ---


def test_write_inserts_missing_and_verifies_current(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (35320,)

    step_write(conn, [1, 2], tracker)

    calls = _cursor(conn).execute.call_args_list
    insert_sql, insert_params = calls[0][0]
    assert "INSERT INTO version_stats" in insert_sql
    assert "GROUP BY cad.version_id" in insert_sql
    assert insert_params == ([1, 2],)
    assert "SELECT card_count FROM version_stats" in calls[1][0][0]
    conn.commit.assert_called_once()


def test_write_fatal_when_current_version_has_no_row(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = None

    with pytest.raises(SystemExit):
        step_write(conn, [1], tracker)


def test_write_rolls_back_and_reraises_on_db_error(tracker):
    conn = _conn()
    _cursor(conn).execute.side_effect = Exception("db error")

    with pytest.raises(Exception, match="db error"):
        step_write(conn, [1], tracker)
    conn.rollback.assert_called_once()


# --- step_write_meta（spec 步骤 4：ON CONFLICT upsert） ---


def test_write_meta_upserts_pipeline_meta(tracker):
    conn = _conn()
    step_write_meta(conn, "v1", "abc", tracker)
    sql, params = _cursor(conn).execute.call_args[0]
    assert "INSERT INTO pipeline_meta" in sql
    assert "ON CONFLICT (table_name) DO UPDATE" in sql
    assert params[:3] == ("version_stats", "v1", "abc")
    conn.commit.assert_called_once()


# --- run() 编排（spec：无缺失 → 更新 meta 后退出；meta 新鲜 → 直接返回） ---


def _patched_run(missing):
    return (
        patch.object(vs_main, "step_get_version", return_value=("v1", "abc")),
        patch.object(vs_main, "step_check_version", return_value=False),
        patch.object(vs_main, "step_find_missing_versions", return_value=missing),
    )


def test_run_no_missing_updates_meta_only(tracker, tmp_path):
    """spec 步骤 2：结果为空 → 不写数据，更新 meta 后正常退出。"""
    p1, p2, p3 = _patched_run([])
    with p1, p2, p3,          patch.object(infra_logging, "_active_pipeline_run_dir", tmp_path),          patch.object(vs_main, "step_write") as mock_write,          patch.object(vs_main, "step_write_meta") as mock_meta:
        with pytest.raises(SystemExit):
            vs_main.run()
    mock_write.assert_not_called()
    mock_meta.assert_called_once()


def test_run_with_missing_calls_write_then_meta(tracker, tmp_path):
    p1, p2, p3 = _patched_run([1, 2])
    with p1, p2, p3,          patch.object(infra_logging, "_active_pipeline_run_dir", tmp_path),          patch.object(vs_main, "step_write") as mock_write,          patch.object(vs_main, "step_write_meta") as mock_meta:
        with pytest.raises(SystemExit):
            vs_main.run()
    mock_write.assert_called_once()
    assert mock_write.call_args.args[1] == [1, 2]  # run 内自建 tracker，不比对该参数
    mock_meta.assert_called_once()


def test_run_meta_fresh_returns_without_processing(tracker, tmp_path):
    p1, p2, p3 = _patched_run([])
    with p1, p2, p3,          patch.object(infra_logging, "_active_pipeline_run_dir", tmp_path),          patch.object(vs_main, "step_check_version", return_value=True),          patch.object(vs_main, "step_write") as mock_write,          patch.object(vs_main, "step_write_meta") as mock_meta:
        assert vs_main.run() is None  # 跳过路径：直接返回，无 summary 退出
    mock_write.assert_not_called()
    mock_meta.assert_not_called()
