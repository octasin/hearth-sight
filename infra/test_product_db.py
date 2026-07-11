"""Tests for product_db module — protobuf parsing and file reading."""

import pytest

from src.infra.product_db import (
    _read_varint,
    _skip,
    walk,
    walk_one,
    product_db,
)


# ── _read_varint ─────────────────────────────────────────────────

class TestReadVarint:
    def test_single_byte(self):
        # 0x01 → value 1, pos advanced by 1
        val, pos = _read_varint(b"\x01", 0)
        assert val == 1
        assert pos == 1

    def test_multi_byte(self):
        # 0xAC 0x02 → (0x2C << 0) | (0x02 << 7) = 44 | 256 = 300
        val, pos = _read_varint(b"\xAC\x02", 0)
        assert val == 300
        assert pos == 2

    def test_three_byte(self):
        # 0x80 0x80 0x01 = 1 << 14 = 16384
        val, pos = _read_varint(b"\x80\x80\x01", 0)
        assert val == 16384
        assert pos == 3

    def test_zero(self):
        val, pos = _read_varint(b"\x00", 0)
        assert val == 0
        assert pos == 1


# ── _skip ────────────────────────────────────────────────────────

class TestSkip:
    def test_skip_varint(self):
        # wire_type 0: skip one varint (2 bytes)
        data = b"\xAC\x02\xFF"
        pos = _skip(data, 0, 0)
        assert pos == 2

    def test_skip_fixed64(self):
        # wire_type 1: skip 8 bytes
        data = b"\x00" * 10
        pos = _skip(data, 0, 1)
        assert pos == 8

    def test_skip_length_delimited(self):
        # wire_type 2: length=3, skip 1 (varint) + 3 (content) = 4 bytes
        data = b"\x03" + b"\x00" * 5
        pos = _skip(data, 0, 2)
        assert pos == 4

    def test_skip_fixed32(self):
        # wire_type 5: skip 4 bytes
        data = b"\x00" * 10
        pos = _skip(data, 0, 5)
        assert pos == 4


# ── walk / walk_one — protobuf field extraction ──────────────────

# A simple protobuf message: field 1 (varint) = 42, field 2 (string) = "hi"
# 08 2A            → field 1 (<< 3 = 8), wire_type 0, value 42
# 12 02 68 69      → field 2 (<< 3 = 18), wire_type 2, length 2, "hi"
_hs_entry = bytes([
    0x0A, 0x07,           # field 1 (string), length 7
    0x68, 0x73, 0x5F, 0x62, 0x65, 0x74, 0x61,  # "hs_beta"
])

_message_with_nested = bytes([
    0x0A,                   # field 1 (string) — outer
    0x07,                   # length 7
    # Inside the nested message:
    0x12,                   # field 2 (string)
    0x03,                   # length 3
    0x66, 0x6F, 0x6F,       # "foo"
])


class TestWalk:
    def test_walk_finds_field(self):
        results = walk(_hs_entry, (1,))
        assert len(results) == 1
        assert results[0] == b"hs_beta"

    def test_walk_field_not_present(self):
        results = walk(_hs_entry, (99,))
        assert results == []

    def test_walk_empty_path(self):
        results = walk(_hs_entry, ())
        assert results == []

    def test_walk_nested_field(self):
        results = walk(_message_with_nested, (1, 2))
        assert len(results) == 1
        assert results[0] == b"foo"

    def test_walk_nested_field_not_found(self):
        results = walk(_message_with_nested, (1, 99))
        assert results == []


class TestWalkOne:
    def test_returns_first_match(self):
        result = walk_one(_hs_entry, (1,))
        assert result == b"hs_beta"

    def test_returns_none_when_missing(self):
        result = walk_one(_hs_entry, (99,))
        assert result is None


# ── read_version_str / read_install_path ─────────────────────────

class TestReadVersionStr:
    def test_returns_string_when_db_exists(self):
        result = product_db.read_version_str()
        if product_db.is_error(result):
            if "product.db not found" in product_db.error_message(result):
                pytest.skip("product.db not found — CI environment")
            pytest.fail(f"Unexpected error: {product_db.error_message(result)}")
        assert isinstance(result, str)
        assert result != ""

    def test_returns_error_when_db_missing(self):
        import src.infra.product_db as _mod
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(_mod.ProductDbModule, "DB_PATH",
                       _mod.Path("X:/nonexistent/product.db"))
            m = _mod.ProductDbModule()
            result = m.read_version_str()
            assert m.is_error(result)


class TestReadInstallPath:
    def test_returns_string_when_db_exists(self):
        result = product_db.read_install_path()
        if product_db.is_error(result):
            if "product.db not found" in product_db.error_message(result):
                pytest.skip("product.db not found — CI environment")
            pytest.fail(f"Unexpected error: {product_db.error_message(result)}")
        assert isinstance(result, str)
        assert result != ""

    def test_returns_error_when_db_missing(self):
        import src.infra.product_db as _mod
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(_mod.ProductDbModule, "DB_PATH",
                       _mod.Path("X:/nonexistent/product.db"))
            m = _mod.ProductDbModule()
            result = m.read_install_path()
            assert m.is_error(result)
