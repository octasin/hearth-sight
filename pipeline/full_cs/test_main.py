import logging
import shutil
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.paths import paths
from src.infra.product_db import product_db
from src.infra.core_hash import core_hash
from src.pipeline.full_cs.main import (
    main,
    check_unchanged,
    step_get_dll,
    step_decompile,
    step_verify,
    step_write_version,
)
import sys
main_module = sys.modules["src.pipeline.full_cs.main"]


class _Fatal(Exception):
    """Raised by tracker.fatal() mock instead of sys.exit()."""


@pytest.fixture
def tracker():
    t = ErrorTracker(logging.getLogger("test"))
    t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
    return t


@pytest.fixture
def project_root(tmp_path):
    with patch.object(paths, "root", return_value=tmp_path):
        yield tmp_path


# ── check_unchanged ─────────────────────────────────────────────────────────

class TestCheckUnchanged:
    def test_version_matches_returns_true(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)
        (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")

        with (
            patch.object(product_db, "read_version_str", return_value="1.0"),
            patch.object(core_hash, "compute", return_value="abc"),
        ):
            assert check_unchanged(tracker) is True

    def test_file_not_exists_returns_false(self, project_root, tracker):
        with (
            patch.object(product_db, "read_version_str", return_value="1.0"),
            patch.object(core_hash, "compute", return_value="abc"),
        ):
            assert check_unchanged(tracker) is False

    def test_content_mismatch_returns_false(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)
        (d / "version").write_text("version_name: old\ncore_hash: old\n", encoding="utf-8")

        with (
            patch.object(product_db, "read_version_str", return_value="new"),
            patch.object(core_hash, "compute", return_value="new"),
        ):
            assert check_unchanged(tracker) is False

    def test_version_str_error_returns_false(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)
        (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")

        with patch.object(product_db, "read_version_str",
                          return_value=product_db._err("fail")):
            assert check_unchanged(tracker) is False

    def test_core_hash_error_returns_false(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)
        (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")

        with (
            patch.object(product_db, "read_version_str", return_value="1.0"),
            patch.object(core_hash, "compute", return_value=core_hash._err("fail")),
        ):
            assert check_unchanged(tracker) is False

    def test_version_file_unreadable_returns_false(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)
        (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")

        with (
            patch.object(product_db, "read_version_str", return_value="1.0"),
            patch.object(core_hash, "compute", return_value="abc"),
            patch.object(Path, "read_text", side_effect=OSError("permission denied")),
        ):
            assert check_unchanged(tracker) is False


# ── step_get_dll ────────────────────────────────────────────────────────────

class TestGetDll:
    def test_game_path_error_calls_fatal(self, tracker):
        with patch.object(paths, "game",
                          return_value=paths._err("no game")):
            with pytest.raises(_Fatal):
                step_get_dll(tracker)

    def test_dll_not_found_calls_fatal(self, tmp_path, tracker):
        with patch.object(paths, "game", return_value=tmp_path):
            with pytest.raises(_Fatal):
                step_get_dll(tracker)

    def test_dll_exists_returns_path(self, tmp_path, tracker):
        managed = tmp_path / "Hearthstone_Data" / "Managed"
        managed.mkdir(parents=True)
        dll = managed / "Assembly-CSharp.dll"
        dll.write_text("fake")

        with patch.object(paths, "game", return_value=tmp_path):
            result = step_get_dll(tracker)

        assert result == dll


# ── step_decompile ──────────────────────────────────────────────────────────

class TestDecompile:
    @pytest.fixture(autouse=True)
    def _mock_root(self, project_root):
        pass

    def test_ilspycmd_not_found_calls_fatal(self, tracker):
        with patch.object(shutil, "which", return_value=None):
            with pytest.raises(_Fatal):
                step_decompile(Path("/fake/dll.dll"), tracker)

    def test_normal_decompile_removes_old_and_calls_ilspycmd(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)
        (d / "old_file.cs").write_text("// old")

        with (
            patch.object(shutil, "which", return_value="/usr/bin/ilspycmd"),
            patch.object(
                subprocess, "run",
                return_value=MagicMock(returncode=0, stderr=""),
            ) as mock_run,
        ):
            result = step_decompile(Path("/fake/dll.dll"), tracker)

        assert not (d / "old_file.cs").exists()
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "-p" in args
        assert "-o" in args
        assert result == d

    def test_ilspycmd_nonzero_exit_calls_fatal(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)

        with (
            patch.object(shutil, "which", return_value="/usr/bin/ilspycmd"),
            patch.object(
                subprocess, "run",
                return_value=MagicMock(returncode=1, stderr="boom"),
            ),
        ):
            with pytest.raises(_Fatal):
                step_decompile(Path("/fake/dll.dll"), tracker)

    def test_output_dir_does_not_exist_skips_removal(self, project_root, tracker):
        with (
            patch.object(shutil, "which", return_value="/usr/bin/ilspycmd"),
            patch.object(
                subprocess, "run",
                return_value=MagicMock(returncode=0, stderr=""),
            ),
        ):
            step_decompile(Path("/fake/dll.dll"), tracker)


# ── step_verify ─────────────────────────────────────────────────────────────

class TestVerify:
    @pytest.fixture(autouse=True)
    def _mock_root(self, project_root):
        pass

    def test_cs_files_exist_passes(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)
        (d / "a.cs").write_text("// a")
        (d / "b.cs").write_text("// b")
        (d / "c.cs").write_text("// c")

        step_verify(tracker)

    def test_no_cs_files_calls_fatal(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)

        with pytest.raises(_Fatal):
            step_verify(tracker)

    def test_nested_cs_files_are_found(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        sub = d / "sub"
        sub.mkdir(parents=True)
        (sub / "nested.cs").write_text("// nested")

        step_verify(tracker)


# ── step_write_version ──────────────────────────────────────────────────────

class TestWriteVersion:
    @pytest.fixture(autouse=True)
    def _mock_root(self, project_root):
        pass

    def test_writes_version_file(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)

        with (
            patch.object(product_db, "read_version_str", return_value="1.0"),
            patch.object(core_hash, "compute", return_value="abc"),
        ):
            step_write_version(tracker)

        content = (project_root / "artifacts" / "full_cs" / "version").read_text("utf-8")
        assert content == "version_name: 1.0\ncore_hash: abc\n"

    def test_version_str_error_logs_and_skips_write(self, project_root, tracker):
        with patch.object(product_db, "read_version_str",
                          return_value=product_db._err("fail")):
            step_write_version(tracker)

        assert tracker.error_count == 1
        assert not (project_root / "artifacts" / "full_cs" / "version").exists()

    def test_core_hash_error_logs_and_skips_write(self, project_root, tracker):
        with (
            patch.object(product_db, "read_version_str", return_value="1.0"),
            patch.object(core_hash, "compute", return_value=core_hash._err("fail")),
        ):
            step_write_version(tracker)

        assert tracker.error_count == 1
        assert not (project_root / "artifacts" / "full_cs" / "version").exists()


# ── main ────────────────────────────────────────────────────────────────────

class TestMain:
    def test_skips_when_unchanged(self, project_root, tracker):
        d = project_root / "artifacts" / "full_cs"
        d.mkdir(parents=True)
        (d / "version").write_text("version_name: 1.0\ncore_hash: abc\n", encoding="utf-8")

        with (
            patch.object(product_db, "read_version_str", return_value="1.0"),
            patch.object(core_hash, "compute", return_value="abc"),
            patch.object(main_module, "step_get_dll") as mock_dll,
            patch.object(main_module, "step_decompile") as mock_decompile,
            patch.object(main_module, "step_verify") as mock_verify,
            patch.object(main_module, "step_write_version") as mock_write,
            patch.object(main_module, "ErrorTracker", return_value=tracker),
            patch.object(main_module, "setup_logger", return_value=logging.getLogger("test")),
        ):
            try:
                main()
            except SystemExit:
                pass

        mock_dll.assert_not_called()
        mock_decompile.assert_not_called()
        mock_verify.assert_not_called()
        mock_write.assert_not_called()
