"""Tests for card_asset_registry pipeline — classify, merge, TOML formatting, I/O steps."""

import logging
import os
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.pipeline.card_asset_registry.main import (
    step4_classify,
    step5_merge,
    step1_version,
    step2_load_existing,
    step3_read_card,
    step6_write,
    OUTPUT_PATH,
)


@pytest.fixture
def tracker():
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    return ErrorTracker(logger)


# ── step4_classify ─────────────────────────────────────────────────────────


class TestStep4Classify:
    """Field type inference."""

    def test_type_locale_string(self, tracker):
        """Dict with m_locValues → locale_string."""
        raw = {"m_name": {"m_locValues": ["Fireball"], "m_locId": 0}}
        result = step4_classify(raw, tracker)
        assert result["m_name"]["type"] == "locale_string"

    def test_type_event_string(self, tracker):
        """int field ending with 'Event' → string (converted in card_raw pipe)."""
        raw = {"m_craftingEvent": 123}
        result = step4_classify(raw, tracker)
        assert result["m_craftingEvent"]["type"] == "string"

    def test_type_number(self, tracker):
        """Plain int → number."""
        raw = {"m_cardTextBuilderType": 4}
        result = step4_classify(raw, tracker)
        assert result["m_cardTextBuilderType"]["type"] == "number"

    def test_type_string(self, tracker):
        """Plain str → string."""
        raw = {"m_artistName": "Some Artist"}
        result = step4_classify(raw, tracker)
        assert result["m_artistName"]["type"] == "string"


# ── step5_merge ────────────────────────────────────────────────────────────


class TestStep5Merge:
    """Merge pipeline fields with human annotations."""

    def test_new_field_defaults(self):
        """New field not in old → name='', no aliases/description."""
        new = {"m_ID": {"type": "number"}}
        old = {}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["name"] == ""
        assert "aliases" not in merged["m_ID"]
        assert "description" not in merged["m_ID"]

    def test_preserves_human_name(self):
        """Non-empty old name preserved."""
        new = {"m_ID": {"type": "number"}}
        old = {"m_ID": {"name": "ID"}}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["name"] == "ID"

    def test_empty_name_becomes_default(self):
        """Empty old name → '' (always present)."""
        new = {"m_ID": {"type": "number"}}
        old = {"m_ID": {"name": ""}}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["name"] == ""

    def test_preserves_aliases(self):
        """Non-empty old aliases preserved."""
        new = {"m_ID": {"type": "number"}}
        old = {"m_ID": {"name": "ID", "aliases": ["id", "dbfId"]}}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["aliases"] == ["id", "dbfId"]

    def test_empty_aliases_omitted(self):
        """Empty aliases → key missing in output."""
        new = {"m_ID": {"type": "number"}}
        old = {"m_ID": {"name": "ID", "aliases": []}}
        merged = step5_merge(new, old)
        assert "aliases" not in merged["m_ID"]

    def test_preserves_description(self):
        """Non-empty description preserved."""
        new = {"m_ID": {"type": "number"}}
        old = {"m_ID": {"name": "ID", "description": "卡牌数据库ID"}}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["description"] == "卡牌数据库ID"

    def test_type_always_from_new(self):
        """Pipeline always overwrites type."""
        new = {"m_ID": {"type": "number"}}
        old = {
            "m_ID": {
                "name": "ID",
                "type": "string",
            }
        }
        merged = step5_merge(new, old)
        assert merged["m_ID"]["type"] == "number"

    def test_orphan_field_preserved(self):
        """Field in old but not in new → preserved unchanged."""
        old = {"m_orphan": {"name": "旧字段", "aliases": ["old"]}}
        new = {}
        merged = step5_merge(new, old)
        assert merged["m_orphan"]["name"] == "旧字段"
        assert merged["m_orphan"]["aliases"] == ["old"]
        assert "type" not in merged["m_orphan"]

    def test_new_name_not_overwritten_by_empty_old(self):
        """When both new and old exist, old empty name doesn't overwrite new default."""
        new = {"m_ID": {"type": "number"}}
        old = {}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["name"] == ""
        assert "aliases" not in merged["m_ID"]




# ── step2_load_existing ────────────────────────────────────────────────────


class TestStep2LoadExisting:
    """Load human annotations from existing card_asset_registry.toml."""

    def test_first_run_returns_empty(self, tmp_path, tracker):
        with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH",
                   str(tmp_path / "nonexistent.toml")):
            result = step2_load_existing(tracker)
        assert result == {}

    def test_loads_annotations(self, tmp_path, tracker):
        toml = tmp_path / "card_asset_registry.toml"
        toml.write_text("""\
[metadata]
version = "1.0"
core_hash = "abc"

[fields.m_ID]
type = "number"
name = "ID"
aliases = ["id", "dbfId"]
description = "卡牌数据库ID"

[fields.m_name]
type = "locale_string"
name = "名称"
""", encoding="utf-8")

        with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(toml)):
            result = step2_load_existing(tracker)

        assert result["m_ID"]["name"] == "ID"
        assert result["m_ID"]["aliases"] == ["id", "dbfId"]
        assert result["m_ID"]["description"] == "卡牌数据库ID"
        assert result["m_ID"]["type"] == "number"
        assert result["m_name"]["name"] == "名称"
        assert result["m_name"]["type"] == "locale_string"

    def test_filters_empty_values(self, tmp_path, tracker):
        """Field with no name/aliases but has type is preserved (manually-added)."""
        toml = tmp_path / "card_asset_registry.toml"
        toml.write_text("""\
[metadata]
version = "1.0"
core_hash = "abc"

[fields.m_ID]
type = "number"
name = ""
aliases = []
""", encoding="utf-8")

        with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(toml)):
            result = step2_load_existing(tracker)

        assert "m_ID" in result
        assert result["m_ID"] == {"type": "number"}

    def test_corrupted_file_fatal(self, tmp_path, tracker):
        toml = tmp_path / "card_asset_registry.toml"
        toml.write_text("not valid toml [[[", encoding="utf-8")

        with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(toml)):
            with pytest.raises(SystemExit):
                step2_load_existing(tracker)


# ── step1_version ──────────────────────────────────────────────────────────


class TestStep1Version:
    """Version detection — get_current_version + toml_is_fresh."""

    def _mock_version(self, version_name, core_hash):
        """Return a mock that returns the given version values."""
        m = MagicMock()
        m.return_value = (version_name, core_hash)
        return m

    def test_no_version_fatal(self, tracker):
        with patch("src.pipeline.card_asset_registry.main.get_current_version",
                   side_effect=SystemExit(1)):
            with pytest.raises(SystemExit):
                step1_version(tracker)

    def test_first_run_returns_values(self, tmp_path, tracker):
        with patch("src.pipeline.card_asset_registry.main.get_current_version",
                   return_value=("36.0.0", "abc123")):
            with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH",
                       str(tmp_path / "nonexistent.toml")):
                version_name, core_hash = step1_version(tracker)
        assert version_name == "36.0.0"
        assert core_hash == "abc123"

    def test_version_match_skips(self, tmp_path, tracker):
        toml = tmp_path / "card_asset_registry.toml"
        toml.write_text("""\
[metadata]
version = "36.0.0"
core_hash = "abc123"
""", encoding="utf-8")

        with patch("src.pipeline.card_asset_registry.main.get_current_version",
                   return_value=("36.0.0", "abc123")):
            with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(toml)):
                version_name, core_hash = step1_version(tracker)
        assert version_name is None
        assert core_hash is None

    def test_version_mismatch_reprocesses(self, tmp_path, tracker):
        toml = tmp_path / "card_asset_registry.toml"
        toml.write_text("""\
[metadata]
version = "35.0.0"
core_hash = "oldhash"
""", encoding="utf-8")

        with patch("src.pipeline.card_asset_registry.main.get_current_version",
                   return_value=("36.0.0", "abc123")):
            with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(toml)):
                version_name, core_hash = step1_version(tracker)
        assert version_name == "36.0.0"
        assert core_hash == "abc123"

    def test_corrupted_toml_reprocesses(self, tmp_path, tracker):
        toml = tmp_path / "card_asset_registry.toml"
        toml.write_text("garbage [[[", encoding="utf-8")

        with patch("src.pipeline.card_asset_registry.main.get_current_version",
                   return_value=("36.0.0", "abc123")):
            with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(toml)):
                version_name, core_hash = step1_version(tracker)
        assert version_name == "36.0.0"
        assert core_hash == "abc123"


# ── step3_read_card ────────────────────────────────────────────────────────


class TestStep3ReadCard:
    """CARD asset reading via dbf."""

    def test_reads_first_record(self, tracker):
        records = [{"m_ID": 1, "m_name": {}}, {"m_ID": 2}]
        with patch("src.pipeline.card_asset_registry.main.dbf") as mock_dbf:
            mock_dbf.read_records.return_value = records
            mock_dbf.is_error.return_value = False
            result = step3_read_card(tracker)
        assert result is records[0]

    def test_asset_missing_fatal(self, tracker):
        with patch("src.pipeline.card_asset_registry.main.dbf") as mock_dbf:
            mock_dbf.read_records.return_value = ("_error", "CARD.asset not found")
            mock_dbf.is_error.return_value = True
            mock_dbf.error_message.return_value = "CARD.asset not found"
            with pytest.raises(SystemExit):
                step3_read_card(tracker)

    def test_zero_records_fatal(self, tracker):
        with patch("src.pipeline.card_asset_registry.main.dbf") as mock_dbf:
            mock_dbf.read_records.return_value = []
            mock_dbf.is_error.return_value = False
            with pytest.raises(SystemExit):
                step3_read_card(tracker)


# ── step6_write ─────────────────────────────────────────────────────────────


class TestStep6Write:
    """Atomic write of card_asset_registry.toml."""

    def test_writes_valid_toml(self, tmp_path, tracker):
        fields = {
            "m_ID": {"type": "number", "name": ""},
        }
        out = tmp_path / "card_asset_registry.toml"
        with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(out)):
            step6_write(tracker, fields, "36.0.0", "abc123")

        assert out.exists()
        content = out.read_text(encoding="utf-8")
        assert 'version = "36.0.0"' in content
        assert '[fields.m_ID]' in content

    def test_overwrites_existing(self, tmp_path, tracker):
        out = tmp_path / "card_asset_registry.toml"
        out.write_text("old content", encoding="utf-8")

        fields = {
            "m_ID": {"type": "number", "name": ""},
        }
        with patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(out)):
            step6_write(tracker, fields, "36.0.0", "abc123")

        content = out.read_text(encoding="utf-8")
        assert "old content" not in content
        assert '[fields.m_ID]' in content
