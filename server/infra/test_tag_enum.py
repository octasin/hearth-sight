"""Tests for TagEnum — parse_bitfield."""

import pytest

from src.server.infra.tag_enum import TagEnum


def make_tag_enum(fwd: dict) -> TagEnum:
    """Build a TagEnum with pre-populated _forward, bypassing PG."""
    te = TagEnum()
    te._forward = fwd
    te._loaded = True
    return te


class TestParseBitfield:
    """parse_bitfield(variant, value) — bit decomposition."""

    def te_simple(self):
        """TagEnum with enum values 1,2,3 mapping to bit positions 0,1,2."""
        return make_tag_enum({
            "s_testNames": {
                0: {"zhCN": "无效"},
                1: {"zhCN": "火焰"},
                2: {"zhCN": "冰霜"},
                3: {"zhCN": "奥术"},
            },
        })

    # ── single bit ──────────────────────────────────────────────────────

    def test_single_bit_1(self):
        """value=1 → bit 0 → single entry."""
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", 1)
        assert result == [{"label": "火焰", "bit": 1}]

    def test_single_bit_2(self):
        """value=2 → bit 1 → single entry."""
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", 2)
        assert result == [{"label": "冰霜", "bit": 2}]

    def test_single_bit_4(self):
        """value=4 → bit 2 → single entry."""
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", 4)
        assert result == [{"label": "奥术", "bit": 4}]

    # ── multiple bits ───────────────────────────────────────────────────

    def test_multiple_bits_3(self):
        """value=3 → bits 0+1 → two entries."""
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", 3)
        assert result == [
            {"label": "火焰", "bit": 1},
            {"label": "冰霜", "bit": 2},
        ]

    def test_multiple_bits_7(self):
        """value=7 → bits 0+1+2 → three entries."""
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", 7)
        assert result == [
            {"label": "火焰", "bit": 1},
            {"label": "冰霜", "bit": 2},
            {"label": "奥术", "bit": 4},
        ]

    def test_multiple_bits_5(self):
        """value=5 → bits 0+2 → flame+arcane, skips frost."""
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", 5)
        assert result == [
            {"label": "火焰", "bit": 1},
            {"label": "奥术", "bit": 4},
        ]

    # ── zero value ──────────────────────────────────────────────────────

    def test_zero_value(self):
        """value=0 → no bits match, no residual → returns None."""
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", 0)
        assert result is None

    # ── residual bits (not covered by any known enum value) ─────────────

    def test_residual_bit_label_none(self):
        """value has a bit not matching any enum → appended with label=None."""
        te = self.te_simple()
        # bit 3 (value 8) is not in the enum (no enum_val=4 to produce 1<<3)
        result = te.parse_bitfield("s_testNames", 9)  # 1 + 8
        assert result == [
            {"label": "火焰", "bit": 1},
            {"label": None, "bit": 8},
        ]

    def test_all_residual(self):
        """All bits are unknown → single residual entry with label=None."""
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", 8)  # bit 3 only
        assert result == [{"label": None, "bit": 8}]

    # ── unknown variant ─────────────────────────────────────────────────

    def test_unknown_variant(self):
        """Variant not in _forward → returns None."""
        te = self.te_simple()
        result = te.parse_bitfield("s_nonexistent", 7)
        assert result is None

    # ── enum value 0 is skipped ─────────────────────────────────────────

    def test_enum_val_zero_skipped(self):
        """enum_val <= 0 is ignored in iteration."""
        te = make_tag_enum({
            "s_test": {
                0: {"zhCN": "ZERO"},
                1: {"zhCN": "ONE"},
            },
        })
        # enum_val=0 → bit_val = 1<<(-1) = 0.5... wait, bit shifts with
        # negative are valid in Python but produce fractional results.
        # The code specifically skips enum_val <= 0, so 0 is not iterated.
        result = te.parse_bitfield("s_test", 1)
        assert result == [{"label": "ONE", "bit": 1}]

    # ── negative value ──────────────────────────────────────────────────

    def test_negative_value(self):
        """Negative value (-1) has all bits set in two's complement.

        All known bits match, then residual = v after clearing known bits.
        With -1 and known bits 1,2,4: residual = -1 & ~7 = -8.
        """
        te = self.te_simple()
        result = te.parse_bitfield("s_testNames", -1)
        assert result is not None
        assert result == [
            {"label": "火焰", "bit": 1},
            {"label": "冰霜", "bit": 2},
            {"label": "奥术", "bit": 4},
            {"label": None, "bit": -8},
        ]
