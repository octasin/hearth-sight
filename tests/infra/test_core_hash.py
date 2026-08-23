"""core_hash——版本身份哈希（dbf.unity3d + Strings/ 内容）。

意图源: docs/specs/infra/core_hash/spec.md（compute = md5(dbf.unity3d 字节 +
Strings/ 全部文件字节)；供 pipeline/version 判变化）。legacy 覆盖好；
补"域外文件不影响"钉住覆盖域边界。
"""

from hashlib import md5
from unittest.mock import patch

import pytest

from src.infra.core_hash import CoreHashModule, hash_file, hash_dir
import src.infra.core_hash as core_hash_mod


class TestHashFile:
    def test_computes_md5_incrementally(self, tmp_path):
        """hash_file 往传入的 md5 对象续喂——支持多文件拼接。"""
        f = tmp_path / "test.bin"
        f.write_bytes(b"hello")
        h = md5()
        hash_file(h, f)
        assert h.hexdigest() == md5(b"hello").hexdigest()

    def test_empty_file(self, tmp_path):
        f = tmp_path / "empty.bin"
        f.write_bytes(b"")
        h = md5()
        hash_file(h, f)
        assert h.hexdigest() == md5(b"").hexdigest()


class TestHashDir:
    def test_hashes_all_files_sorted(self, tmp_path):
        """文件按路径序喂入（排序保证跨机器/跨次一致）。"""
        d = tmp_path / "dir"
        d.mkdir()
        (d / "b.txt").write_text("b", encoding="utf-8")
        (d / "a.txt").write_text("a", encoding="utf-8")
        sub = d / "sub"
        sub.mkdir()
        (sub / "c.txt").write_text("c", encoding="utf-8")

        h = md5()
        hash_dir(h, d)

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
    dbf = tmp_path / "Data" / "Win"
    dbf.mkdir(parents=True)
    (dbf / "dbf.unity3d").write_bytes(b"fake dbf")

    strings = tmp_path / "Strings" / "zhCN"
    strings.mkdir(parents=True)
    (strings / "GLOBAL.txt").write_text("TAG\tTEXT\n", encoding="utf-8")


def _compute(game_path):
    """返回 (模块实例, 结果)——哨兵按实例隔离，判定须用同一实例。"""
    m = CoreHashModule()
    with patch.object(core_hash_mod.paths, "game", return_value=game_path):
        return m, m.compute()


class TestCompute:
    def test_returns_32_char_hex(self, tmp_path):
        _setup_game_dir(tmp_path)
        _, result = _compute(tmp_path)
        assert isinstance(result, str)
        assert len(result) == 32

    def test_same_input_same_hash(self, tmp_path):
        _setup_game_dir(tmp_path)
        assert _compute(tmp_path)[1] == _compute(tmp_path)[1]

    def test_sensitive_to_strings_content(self, tmp_path):
        import shutil
        _setup_game_dir(tmp_path)
        d2 = tmp_path / "copy"
        shutil.copytree(tmp_path, d2)
        (d2 / "Strings" / "zhCN" / "GLOBAL.txt").write_text("CHANGED\n", encoding="utf-8")
        assert _compute(tmp_path)[1] != _compute(d2)[1]

    def test_files_outside_domain_do_not_affect_hash(self, tmp_path):
        """spec 覆盖域 = dbf.unity3d + Strings/——安装目录其他文件不入哈希。"""
        _setup_game_dir(tmp_path)
        before = _compute(tmp_path)[1]
        (tmp_path / "Hearthstone.exe").write_bytes(b"irrelevant")
        (tmp_path / "Logs" / "boot.log").parent.mkdir()
        (tmp_path / "Logs" / "boot.log").write_text("noise", encoding="utf-8")
        assert _compute(tmp_path)[1] == before

    def test_error_when_dbf_missing(self, tmp_path):
        strings = tmp_path / "Strings" / "zhCN"
        strings.mkdir(parents=True)
        (strings / "GLOBAL.txt").write_text("TAG\tTEXT\n", encoding="utf-8")
        m, result = _compute(tmp_path)
        assert m.is_error(result)
        assert "dbf.unity3d not found" in m.error_message(result)

    def test_error_when_strings_missing(self, tmp_path):
        dbf = tmp_path / "Data" / "Win"
        dbf.mkdir(parents=True)
        (dbf / "dbf.unity3d").write_bytes(b"fake dbf")
        m, result = _compute(tmp_path)
        assert m.is_error(result)
        assert "Strings" in m.error_message(result)
