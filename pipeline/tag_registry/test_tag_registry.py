"""Tests for tag_registry pipeline — aliases, finalize, TOML formatting."""

import pytest

from src.pipeline.tag_registry.main import (
    build_aliases,
    step8_finalize,
    format_toml,
)


# ── build_aliases ────────────────────────────────────────────────────

class TestBuildAliases:
    def test_generates_lower_and_upper(self):
        result = build_aliases("COST", [])
        assert "cost" in result
        assert "COST" in result

    def test_preserves_human_added_entries(self):
        result = build_aliases("COST", ["tag48"])
        assert result == ["cost", "COST", "tag48"]

    def test_deduplicates(self):
        result = build_aliases("COST", ["cost", "COST"])
        assert result == ["cost", "COST"]

    def test_lower_and_upper_same(self):
        result = build_aliases("abc", [])
        assert result == ["abc", "ABC"]

    def test_empty_existing(self):
        result = build_aliases("ABC", [])
        assert len(result) == 2


# ── step8_finalize ──────────────────────────────────────────────────

class TestFinalize:
    def test_new_when_unknown_and_first_seen_this_version(self):
        tags = {
            "999": {"type": "unknown", "first_seen_version": "1.0"},
        }
        step8_finalize(tags, "1.0", set())
        assert tags["999"]["status"] == "new"

    def test_pending_when_unknown_older_version(self):
        tags = {
            "48": {"type": "unknown", "first_seen_version": "0.9"},
        }
        step8_finalize(tags, "1.0", set())
        assert tags["48"]["status"] == "pending"

    def test_done_when_type_is_annotated(self):
        tags = {
            "48": {"type": "scalar", "first_seen_version": "1.0"},
        }
        step8_finalize(tags, "1.0", set())
        assert tags["48"]["status"] == "done"

    def test_skips_status_changed_tags(self):
        tags = {
            "48": {"type": "unknown", "first_seen_version": "1.0"},
        }
        step8_finalize(tags, "1.0", {"48"})
        assert "status" not in tags["48"]

    def test_skips_retired_tags(self):
        tags = {
            "48": {"type": "unknown", "status": "retired", "first_seen_version": "0.9"},
        }
        step8_finalize(tags, "1.0", set())
        assert tags["48"]["status"] == "retired"

    def test_mixed_tags(self):
        tags = {
            "1": {"type": "unknown", "first_seen_version": "1.0"},
            "2": {"type": "scalar", "first_seen_version": "0.9"},
            "3": {"type": "unknown", "first_seen_version": "0.9", "status": "retired"},
        }
        step8_finalize(tags, "1.0", set())
        assert tags["1"]["status"] == "new"
        assert tags["2"]["status"] == "done"
        assert tags["3"]["status"] == "retired"


# ── format_toml ──────────────────────────────────────────────────────

class TestFormatToml:
    def test_outputs_metadata(self):
        metadata = {
            "version": "1.0", "core_hash": "abc",
            "class": {1: "死亡骑士", 2: "德鲁伊"},
        }
        result = format_toml(metadata, {})
        assert '[metadata]' in result
        assert 'version = "1.0"' in result
        assert '[metadata.class]' in result
        assert '1 = "死亡骑士"' in result

    def test_outputs_fallback(self):
        metadata = {
            "version": "1.0", "core_hash": "abc",
            "class.fallback": {13: "WHIZBANG"},
        }
        result = format_toml(metadata, {})
        assert '[metadata.class.fallback]' in result
        assert '13 = "WHIZBANG"' in result

    def test_outputs_tag_with_fields(self):
        metadata = {"version": "1.0", "core_hash": "abc"}
        tags = {
            "48": {
                "name": "法力值消耗",
                "type": "scalar",
                "game_tag_name": "COST",
                "aliases": ["cost", "COST"],
                "status": "done",
                "first_seen_version": "35.6.0",
                "card_count": 35314,
            },
        }
        result = format_toml(metadata, tags)
        assert '[tags.48]' in result
        assert 'name = "\\u6cd5\\u529b\\u503c\\u6d88\\u8017"' in result or '法力值消耗' in result
        assert 'type = "scalar"' in result
        assert 'game_tag_name = "COST"' in result
        assert 'aliases = ["cost", "COST"]' in result
        assert 'status = "done"' in result
        assert "card_count = 35314" in result

    def test_tags_sorted_by_id(self):
        metadata = {"version": "1.0", "core_hash": "abc"}
        tags = {
            "200": {"type": "unknown", "status": "new", "first_seen_version": "1.0", "card_count": 0},
            "10": {"type": "scalar", "status": "done", "first_seen_version": "1.0", "card_count": 100},
        }
        result = format_toml(metadata, tags)
        idx10 = result.index("[tags.10]")
        idx200 = result.index("[tags.200]")
        assert idx10 < idx200

    def test_omits_optional_fields_when_absent(self):
        metadata = {"version": "1.0", "core_hash": "abc"}
        tags = {
            "1": {"type": "unknown", "status": "new",
                   "first_seen_version": "1.0", "card_count": 0},
        }
        result = format_toml(metadata, tags)
        assert "enum_ref" not in result
        assert "keyword_name" not in result
        assert "review_reason" not in result
