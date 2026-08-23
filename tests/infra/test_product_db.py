"""product_db——protobuf 解析（varint/walk）与 Battle.net product.db 读取。

意图源: docs/specs/infra/product_db/spec.md（read_install_path/
read_version_str 从 Battle.net Agent product.db 提取；所有失败统一哨兵）。
protobuf 手写字节边界全集保留（legacy 覆盖好）；MonkeyPatch.context 改
patch.object（战役风格规则）；真实 product.db 读取为环境 smoke（缺失 skip）。
"""

from pathlib import Path
from unittest.mock import patch

import pytest

from src.infra.product_db import (
    _read_varint,
    _skip,
    walk,
    walk_one,
    product_db,
)
import src.infra.product_db as product_db_mod


# ── _read_varint ─────────────────────────────────────────────────

class TestReadVarint:
    def test_single_byte(self):
        val, pos = _read_varint(b"\x01", 0)
        assert (val, pos) == (1, 1)

    def test_multi_byte(self):
        """0xAC 0x02 → (0x2C) | (0x02 << 7) = 300。"""
        val, pos = _read_varint(b"\xAC\x02", 0)
        assert (val, pos) == (300, 2)

    def test_three_byte(self):
        val, pos = _read_varint(b"\x80\x80\x01", 0)
        assert (val, pos) == (16384, 3)

    def test_zero(self):
        val, pos = _read_varint(b"\x00", 0)
        assert (val, pos) == (0, 1)


# ── _skip ────────────────────────────────────────────────────────

class TestSkip:
    def test_wire_types(self):
        # wire_type 0: 跳一个 varint（此处 2 字节）
        assert _skip(b"\xAC\x02\xFF", 0, 0) == 2
        # wire_type 1: 跳 8 字节
        assert _skip(b"\x00" * 10, 0, 1) == 8
        # wire_type 2: 跳 1（长度 varint）+ 3（内容）
        assert _skip(b"\x03" + b"\x00" * 5, 0, 2) == 4
        # wire_type 5: 跳 4 字节
        assert _skip(b"\x00" * 10, 0, 5) == 4


# ── walk / walk_one — protobuf 字段提取 ──────────────────────────

# field 1 (string), length 7 → "hs_beta"
_hs_entry = bytes([
    0x0A, 0x07,
    0x68, 0x73, 0x5F, 0x62, 0x65, 0x74, 0x61,  # "hs_beta"
])

# field 1 (string) 内嵌 field 2 (string) → "foo"
_message_with_nested = bytes([
    0x0A, 0x07,
    0x12, 0x03,
    0x66, 0x6F, 0x6F,  # "foo"
])


class TestWalk:
    def test_finds_field_and_misses(self):
        assert walk(_hs_entry, (1,)) == [b"hs_beta"]
        assert walk(_hs_entry, (99,)) == []
        assert walk(_hs_entry, ()) == []

    def test_nested_path(self):
        assert walk(_message_with_nested, (1, 2)) == [b"foo"]
        assert walk(_message_with_nested, (1, 99)) == []


class TestWalkOne:
    def test_first_match_and_missing(self):
        assert walk_one(_hs_entry, (1,)) == b"hs_beta"
        assert walk_one(_hs_entry, (99,)) is None


# ── read_version_str / read_install_path ─────────────────────────

def _missing_db_module():
    m = product_db_mod.ProductDbModule()
    env = patch.object(product_db_mod.ProductDbModule, "DB_PATH",
                       Path("X:/nonexistent/product.db"))
    return m, env


class TestRealReaders:
    @pytest.mark.parametrize("method", ["read_version_str", "read_install_path"])
    def test_env_smoke_or_skip(self, method):
        """真实 product.db 存在则返回非空 str（未装 Battle.net 则 skip）。"""
        result = getattr(product_db, method)()
        if product_db.is_error(result):
            assert "product.db not found" in product_db.error_message(result)
            pytest.skip("product.db not found")
        assert isinstance(result, str)
        assert result != ""

    @pytest.mark.parametrize("method", ["read_version_str", "read_install_path"])
    def test_error_when_db_missing(self, method):
        m, env = _missing_db_module()
        with env:
            result = getattr(m, method)()
        assert m.is_error(result)
