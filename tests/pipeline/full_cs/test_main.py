"""意图源: docs/specs/pipeline/full_cs/spec.md（版本比对跳步/DLL 定位/删旧重建反编译/校验/版本文件）。"""

import shutil
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.infra.core_hash import core_hash
from src.infra.paths import paths
from src.infra.product_db import product_db
import src.pipeline.full_cs.main as main_module
from src.pipeline.full_cs.main import (
    check_unchanged,
    run,
    step_decompile,
    step_get_dll,
    step_verify,
    step_write_version,
)


@pytest.fixture
def project_root(tmp_path):
    with patch.object(paths, "root", return_value=tmp_path):
        yield tmp_path


def _full_cs_dir(project_root):
    d = project_root / "artifacts" / "full_cs"
    d.mkdir(parents=True, exist_ok=True)
    return d


# --- check_unchanged（spec 步骤 0：版本完全匹配才跳步） ---


def test_check_unchanged_match_returns_true(project_root, tracker):
    d = _full_cs_dir(project_root)
    (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")
    with patch.object(product_db, "read_version_str", return_value="1.0"), \
         patch.object(core_hash, "compute", return_value="abc"):
        assert check_unchanged(tracker) is True


def test_check_unchanged_no_version_file_returns_false(project_root, tracker):
    with patch.object(product_db, "read_version_str", return_value="1.0"), \
         patch.object(core_hash, "compute", return_value="abc"):
        assert check_unchanged(tracker) is False


def test_check_unchanged_content_mismatch_returns_false(project_root, tracker):
    d = _full_cs_dir(project_root)
    (d / "version").write_text("version_name: old\ncore_hash: old\n", encoding="utf-8")
    with patch.object(product_db, "read_version_str", return_value="new"), \
         patch.object(core_hash, "compute", return_value="new"):
        assert check_unchanged(tracker) is False


def test_check_unchanged_version_error_returns_false(project_root, tracker):
    d = _full_cs_dir(project_root)
    (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")
    with patch.object(product_db, "read_version_str", return_value=product_db._err("fail")):
        assert check_unchanged(tracker) is False


def test_check_unchanged_hash_error_returns_false(project_root, tracker):
    d = _full_cs_dir(project_root)
    (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")
    with patch.object(product_db, "read_version_str", return_value="1.0"), \
         patch.object(core_hash, "compute", return_value=core_hash._err("fail")):
        assert check_unchanged(tracker) is False


def test_check_unchanged_unreadable_version_file_returns_false(project_root, tracker):
    d = _full_cs_dir(project_root)
    # version 路径是目录 → read_text 抛 OSError → 视为需重反编译
    (d / "version").mkdir()
    with patch.object(product_db, "read_version_str", return_value="1.0"), \
         patch.object(core_hash, "compute", return_value="abc"):
        assert check_unchanged(tracker) is False


# --- step_get_dll（spec 步骤 1：路径失败/DLL 缺失 → fatal） ---


def test_get_dll_fatal_on_game_path_error(tracker):
    with patch.object(paths, "game", return_value=paths._err("no game")):
        with pytest.raises(SystemExit):
            step_get_dll(tracker)


def test_get_dll_fatal_when_dll_missing(tmp_path, tracker):
    with patch.object(paths, "game", return_value=str(tmp_path)):
        with pytest.raises(SystemExit):
            step_get_dll(tracker)


def test_get_dll_returns_dll_path(tmp_path, tracker):
    managed = tmp_path / "Hearthstone_Data" / "Managed"
    managed.mkdir(parents=True)
    dll = managed / "Assembly-CSharp.dll"
    dll.write_text("fake")
    with patch.object(paths, "game", return_value=str(tmp_path)):
        assert step_get_dll(tracker) == dll


# --- step_decompile（spec 步骤 2：删旧重建，ilspycmd 不可用/失败 → fatal） ---


def test_decompile_fatal_when_ilspycmd_missing(project_root, tracker):
    with patch.object(shutil, "which", return_value=None):
        with pytest.raises(SystemExit):
            step_decompile(Path("/fake/dll.dll"), tracker)


def test_decompile_removes_old_and_invokes_ilspycmd(project_root, tracker):
    d = _full_cs_dir(project_root)
    (d / "old_file.cs").write_text("// old")

    with patch.object(shutil, "which", return_value="/usr/bin/ilspycmd"), \
         patch.object(subprocess, "run",
                      return_value=MagicMock(returncode=0, stderr="")) as mock_run:
        result = step_decompile(Path("/fake/dll.dll"), tracker)

    assert not (d / "old_file.cs").exists()  # 删旧重建，无残留
    args = mock_run.call_args[0][0]
    assert "ilspycmd" in args and "-p" in args and "-o" in args
    assert result == d


def test_decompile_fatal_on_nonzero_exit(project_root, tracker):
    _full_cs_dir(project_root)
    with patch.object(shutil, "which", return_value="/usr/bin/ilspycmd"), \
         patch.object(subprocess, "run",
                      return_value=MagicMock(returncode=1, stderr="boom")):
        with pytest.raises(SystemExit):
            step_decompile(Path("/fake/dll.dll"), tracker)


def test_decompile_no_existing_output_dir_ok(project_root, tracker):
    with patch.object(shutil, "which", return_value="/usr/bin/ilspycmd"), \
         patch.object(subprocess, "run",
                      return_value=MagicMock(returncode=0, stderr="")):
        step_decompile(Path("/fake/dll.dll"), tracker)


# --- step_verify（spec 步骤 3：非空校验，嵌套 .cs 有效） ---


def test_verify_cs_files_pass(project_root, tracker):
    d = _full_cs_dir(project_root)
    (d / "a.cs").write_text("// a")
    step_verify(tracker)


def test_verify_fatal_when_no_cs_files(project_root, tracker):
    _full_cs_dir(project_root)
    with pytest.raises(SystemExit):
        step_verify(tracker)


def test_verify_finds_nested_cs_files(project_root, tracker):
    sub = _full_cs_dir(project_root) / "sub"
    sub.mkdir()
    (sub / "nested.cs").write_text("// nested")
    step_verify(tracker)


# --- step_write_version（spec 步骤 4：格式 version_name+core_hash；infra 失败 → error 不写） ---


def test_write_version_writes_exact_format(project_root, tracker):
    _full_cs_dir(project_root)
    with patch.object(product_db, "read_version_str", return_value="1.0"), \
         patch.object(core_hash, "compute", return_value="abc"):
        step_write_version(tracker)
    content = (project_root / "artifacts" / "full_cs" / "version").read_text("utf-8")
    assert content == "version_name: 1.0\ncore_hash: abc\n"


def test_write_version_error_skips_write(project_root, tracker):
    _full_cs_dir(project_root)
    with patch.object(product_db, "read_version_str", return_value=product_db._err("fail")):
        step_write_version(tracker)
    assert tracker.error_count == 1
    assert not (project_root / "artifacts" / "full_cs" / "version").exists()


def test_write_version_hash_error_skips_write(project_root, tracker):
    _full_cs_dir(project_root)
    with patch.object(product_db, "read_version_str", return_value="1.0"), \
         patch.object(core_hash, "compute", return_value=core_hash._err("fail")):
        step_write_version(tracker)
    assert tracker.error_count == 1
    assert not (project_root / "artifacts" / "full_cs" / "version").exists()


# --- run()（spec 处理流程：匹配跳步 / 不匹配全链执行） ---


def _patched_run(tracker):
    return (
        patch.object(main_module, "step_get_dll"),
        patch.object(main_module, "step_decompile"),
        patch.object(main_module, "step_verify"),
        patch.object(main_module, "step_write_version"),
        patch.object(main_module, "ErrorTracker", return_value=tracker),
        patch.object(main_module, "setup_logger", return_value=tracker.logger),
    )


def test_run_skips_all_steps_when_unchanged(project_root, tracker):
    d = _full_cs_dir(project_root)
    (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")
    p_dll, p_dec, p_ver, p_wv, p_et, p_sl = _patched_run(tracker)
    with patch.object(product_db, "read_version_str", return_value="1.0"), \
         patch.object(core_hash, "compute", return_value="abc"), \
         p_dll as m_dll, p_dec as m_dec, p_ver as m_ver, p_wv as m_wv, p_et, p_sl:
        with pytest.raises(SystemExit) as exc:
            run()
    assert exc.value.code == 0
    m_dll.assert_not_called()
    m_dec.assert_not_called()
    m_ver.assert_not_called()
    m_wv.assert_not_called()


def test_run_executes_full_chain_when_changed(project_root, tracker):
    p_dll, p_dec, p_ver, p_wv, p_et, p_sl = _patched_run(tracker)
    with patch.object(main_module, "check_unchanged", return_value=False), \
         p_dll as m_dll, p_dec as m_dec, p_ver as m_ver, p_wv as m_wv, p_et, p_sl:
        with pytest.raises(SystemExit) as exc:
            run()
    assert exc.value.code == 0
    m_dll.assert_called_once()
    m_dec.assert_called_once()
    m_ver.assert_called_once()
    m_wv.assert_called_once()
