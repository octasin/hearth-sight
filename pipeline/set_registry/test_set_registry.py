"""Tests for set_registry pipeline — is_wild/is_standard derivation, name resolution, TOML formatting."""

import sys
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.pipeline.set_registry.main import (
    derive_is_wild,
    derive_is_standard,
    step8_resolve_names,
    step2_load_existing,
    format_toml,
    ROTATE_YEAR,
    WILD_EXCLUDED_SET_IDS,
    STORE_PATH,
)


@pytest.fixture
def tracker():
    import logging
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    t = ErrorTracker(logger)
    return t


# ── derive_is_standard ────────────────────────────────────────────────

class TestDeriveIsStandard:
    def test_always_is_true(self):
        assert derive_is_standard("always") is True

    def test_never_is_false(self):
        assert derive_is_standard("never") is False

    def test_empty_is_none(self):
        assert derive_is_standard("") is None

    def test_pre_future_year_is_true(self):
        assert derive_is_standard("pre_set_rotation_2027") is True

    def test_pre_past_year_is_false(self):
        assert derive_is_standard("pre_set_rotation_2025") is False

    def test_pre_current_year_is_false(self):
        assert derive_is_standard(f"pre_set_rotation_{ROTATE_YEAR}") is False

    def test_post_past_year_is_true(self):
        assert derive_is_standard("post_set_rotation_2025") is True

    def test_post_future_year_is_false(self):
        assert derive_is_standard("post_set_rotation_2027") is False

    def test_post_current_year_is_true(self):
        assert derive_is_standard(f"post_set_rotation_{ROTATE_YEAR}") is True

    def test_unknown_pattern_is_none(self):
        assert derive_is_standard("weird_event") is None


# ── derive_is_wild ────────────────────────────────────────────────────

class TestDeriveIsWild:
    def test_collectible_default_is_true(self):
        entry = {"is_collectible": True, "set_filter_event": "always"}
        assert derive_is_wild(1, entry) is True

    def test_not_collectible_is_false(self):
        entry = {"is_collectible": False, "set_filter_event": "always"}
        assert derive_is_wild(1, entry) is False

    def test_excluded_set_id_is_false(self):
        excluded = next(iter(WILD_EXCLUDED_SET_IDS))
        entry = {"is_collectible": True, "set_filter_event": "always"}
        assert derive_is_wild(excluded, entry) is False

    def test_set_filter_never_is_false(self):
        entry = {"is_collectible": True, "set_filter_event": "never"}
        assert derive_is_wild(1, entry) is False

    def test_set_filter_always_is_true(self):
        entry = {"is_collectible": True, "set_filter_event": "always"}
        assert derive_is_wild(1, entry) is True

    def test_set_filter_unknown_is_true_by_default(self):
        entry = {"is_collectible": True, "set_filter_event": "pre_something"}
        assert derive_is_wild(1, entry) is True


# ── step8_resolve_names ───────────────────────────────────────────────

class TestResolveNames:
    def test_three_level_lookup(self, tracker):
        card_set = [{"m_ID": 1}, {"m_ID": 2}]
        tag_card_set = {1: "BASIC", 2: "CLASSIC"}
        card_set_names = {"BASIC": "GLOBAL_BASIC", "CLASSIC": "GLOBAL_CLASSIC"}
        global_txt = {"GLOBAL_BASIC": "基本", "GLOBAL_CLASSIC": "经典"}

        result = step8_resolve_names(tracker, card_set, tag_card_set,
                                       card_set_names, global_txt)
        assert result == {1: "基本", 2: "经典"}

    def test_missing_enum_name_returns_empty(self, tracker):
        card_set = [{"m_ID": 99}]
        result = step8_resolve_names(tracker, card_set, {}, {}, {})
        assert result[99] == ""

    def test_missing_global_key_returns_empty(self, tracker):
        card_set = [{"m_ID": 1}]
        tag_card_set = {1: "UNKNOWN"}
        result = step8_resolve_names(tracker, card_set, tag_card_set, {}, {})
        assert result[1] == ""

    def test_skips_none_id(self, tracker):
        card_set = [{"m_ID": None}]
        result = step8_resolve_names(tracker, card_set, {}, {}, {})
        assert result == {}


# ── step2_load_existing ───────────────────────────────────────────────

class TestLoadExisting:
    def test_first_run_returns_empty(self, tmp_path, tracker):
        with patch("src.pipeline.set_registry.main.STORE_PATH",
                   str(tmp_path / "nonexistent.toml")):
            old_is_wild, old_names = step2_load_existing(tracker)
        assert old_is_wild == {}
        assert old_names == {}

    def test_loads_is_wild_and_name(self, tmp_path, tracker):
        toml = tmp_path / "set_registry.toml"
        toml.write_text("""
[metadata]
version = "1.0"
core_hash = "abc"

[set.2]
name = "基本"
is_wild = true
is_standard = false

[set.3]
name = ""
is_wild = false
""", encoding="utf-8")

        with patch("src.pipeline.set_registry.main.STORE_PATH", str(toml)):
            old_is_wild, old_names = step2_load_existing(tracker)

        assert old_is_wild == {2: True, 3: False}
        assert old_names == {2: "基本"}  # empty name not kept


# ── format_toml ────────────────────────────────────────────────────────

class TestFormatToml:
    def test_outputs_metadata_and_sets(self):
        sets = {
            2: {
                "name": "基本", "is_wild": True,
                "enum_name": "BASIC", "release_order": 1,
                "is_collectible": True, "is_expansion": False,
                "craftable_when_wild": False, "set_filter_event": "always",
                "standard_event": "always",
            }
        }
        result = format_toml("1.0", "abc", "甲虫年", "迅猛龙年", sets)
        assert '[metadata]' in result
        assert 'version = "1.0"' in result
        assert 'core_hash = "abc"' in result
        assert '[set.2]' in result
        assert 'name = "基本"' in result
        assert 'is_wild = true' in result
        assert 'enum_name = "BASIC"' in result

    def test_omits_is_standard_when_absent(self):
        sets = {1: {"name": "test", "is_wild": False, "enum_name": "TEST",
                     "release_order": 0, "is_collectible": False,
                     "is_expansion": False, "craftable_when_wild": False,
                     "set_filter_event": "", "standard_event": ""}}
        result = format_toml("1.0", "abc", "", "", sets)
        assert "is_standard" not in result

    def test_sets_sorted_by_id(self):
        sets = {3: {"name": "c"}, 1: {"name": "a"}, 2: {"name": "b"}}
        # Add required auto fields to avoid key errors
        for e in sets.values():
            e.update({"is_wild": False, "enum_name": "X", "release_order": 0,
                       "is_collectible": False, "is_expansion": False,
                       "craftable_when_wild": False, "set_filter_event": "",
                       "standard_event": ""})
        result = format_toml("1.0", "abc", "", "", sets)
        idx1 = result.index("[set.1]")
        idx2 = result.index("[set.2]")
        idx3 = result.index("[set.3]")
        assert idx1 < idx2 < idx3
