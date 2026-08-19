"""Tests for core_hash — version identity computation."""

from hashlib import md5
from unittest.mock import patch

import pytest

from src.infra.core_hash import CoreHashModule, hash_file, hash_dir
import src.infra.core_hash as core_hash_mod


class TestHashFile:
    def test_computes_md5(self, tmp_path):
        f = tmp_path / "test.bin"
        f.write_bytes(b"hello")
        h = md5()
        hash_file(h, f)
        assert h.hexdigest() == md5(b"hello").hexdigest()

    def test_handles_empty_file(self, tmp_path):
        f = tmp_path / "empty.bin"
        f.write_bytes(b"")
        h = md5()
        hash_file(h, f)
        assert h.hexdigest() == md5(b"").hexdigest()


class TestHashDir:
    def test_hashes_all_files_sorted(self, tmp_path):
        d = tmp_path / "dir"
        d.mkdir()
        (d / "b.txt").write_text("b", encoding="utf-8")
        (d / "a.txt").write_text("a", encoding="utf-8")
        sub = d / "sub"
        sub.mkdir()
        (sub / "c.txt").write_text("c", encoding="utf-8")

        h = md5()
        hash_dir(h, d)

        # Manual computation: sorted paths: a.txt, b.txt, sub/c.txt
        expected = md5()
        expected.update(b"a")
        expected.update(b"b")
        expected.update(b"c")
        assert h.hexdigest() == expected.hexdigest()

    def test_empty_dir(self, tmp_path):
        d = tmp_path / "empty"
        d.mkdir()
        h = md5()
        hash_dir(h, d)
        assert h.hexdigest() == md5().hexdigest()


def _setup_game_dir(tmp_path):
    """Set up a minimal game directory with dbf.unity3d and Strings/."""
    dbf = tmp_path / "Data" / "Win"
    dbf.mkdir(parents=True)
    (dbf / "dbf.unity3d").write_bytes(b"fake dbf")

    strings = tmp_path / "Strings" / "zhCN"
    strings.mkdir(parents=True)
    (strings / "GLOBAL.txt").write_text("TAG\tTEXT\n", encoding="utf-8")


class TestCompute:
    def test_returns_hex_string(self, tmp_path):
        _setup_game_dir(tmp_path)
        m = CoreHashModule()
        with patch.object(core_hash_mod.paths, "game", return_value=tmp_path):
            result = m.compute()
        assert isinstance(result, str)
        assert len(result) == 32

    def test_same_input_same_hash(self, tmp_path):
        _setup_game_dir(tmp_path)

        def compute():
            m = CoreHashModule()
            with patch.object(core_hash_mod.paths, "game", return_value=tmp_path):
                return m.compute()

        assert compute() == compute()

    def test_different_input_different_hash(self, tmp_path):
        _setup_game_dir(tmp_path)
        import shutil

        d2 = tmp_path / "copy"
        shutil.copytree(tmp_path, d2)

        def compute(game_path):
            m = CoreHashModule()
            with patch.object(core_hash_mod.paths, "game", return_value=game_path):
                return m.compute()

        h1 = compute(tmp_path)
        (d2 / "Strings" / "zhCN" / "GLOBAL.txt").write_text("CHANGED\n", encoding="utf-8")
        h2 = compute(d2)
        assert h1 != h2

    def test_error_when_dbf_missing(self, tmp_path):
        strings = tmp_path / "Strings" / "zhCN"
        strings.mkdir(parents=True)
        (strings / "GLOBAL.txt").write_text("TAG\tTEXT\n", encoding="utf-8")

        m = CoreHashModule()
        with patch.object(core_hash_mod.paths, "game", return_value=tmp_path):
            result = m.compute()
        assert m.is_error(result)

    def test_error_when_strings_missing(self, tmp_path):
        dbf = tmp_path / "Data" / "Win"
        dbf.mkdir(parents=True)
        (dbf / "dbf.unity3d").write_bytes(b"fake dbf")

        m = CoreHashModule()
        with patch.object(core_hash_mod.paths, "game", return_value=tmp_path):
            result = m.compute()
        assert m.is_error(result)
