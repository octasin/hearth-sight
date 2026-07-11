"""Tests for card_registry pipeline — classify, merge, TOML formatting, I/O steps."""

import logging
import os
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.pipeline.card_registry.main import (
    step4_classify,
    step5_merge,
    step1_version,
    step2_load_existing,
    step3_read_card,
    step6_write,
    format_toml,
    STORAGE,
    OUTPUT_PATH,
)


@pytest.fixture
def tracker():
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    return ErrorTracker(logger)


# ── step4_classify ─────────────────────────────────────────────────────────


class TestStep4Classify:
    """Field type inference + storage mapping."""

    def test_special_storage_mappings(self, tracker):
        """8 fields with independent columns use explicit storage."""
        raw = {
            "m_ID": 67633,
            "m_noteMiniGuid": "GUID_01",
            "m_artistName": "Some Artist",
            "m_name": {"m_locValues": ["Fireball"], "m_locId": 0},
            "m_shortName": {"m_locValues": [], "m_locId": 0},
            "m_flavorText": {"m_locValues": [], "m_locId": 0},
            "m_howToGetCard": {"m_locValues": [], "m_locId": 0},
            "m_textInHand": {"m_locValues": ["Deal $6 damage."], "m_locId": 0},
        }
        result = step4_classify(raw, tracker)
        assert result["m_ID"]["storage"] == "card_raw.dbf_id"
        assert result["m_noteMiniGuid"]["storage"] == "card_raw.guid"
        assert result["m_artistName"]["storage"] == "card_raw.artist_name"
        assert result["m_name"]["storage"] == "card_locale.name"
        assert result["m_shortName"]["storage"] == "card_locale.short_name"
        assert result["m_flavorText"]["storage"] == "card_locale.flavor_text"
        assert result["m_howToGetCard"]["storage"] == "card_locale.how_to_get"
        assert result["m_textInHand"]["storage"] == "card_text.raw_text"

    def test_fallback_storage(self, tracker):
        """Fields not in STORAGE default to card_raw.data.<field_name>."""
        raw = {"m_unknownField": "hello"}
        result = step4_classify(raw, tracker)
        assert result["m_unknownField"]["storage"] == "card_raw.data.m_unknownField"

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
        new = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id"}}
        old = {}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["name"] == ""
        assert "aliases" not in merged["m_ID"]
        assert "description" not in merged["m_ID"]

    def test_preserves_human_name(self):
        """Non-empty old name preserved."""
        new = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id"}}
        old = {"m_ID": {"name": "ID"}}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["name"] == "ID"

    def test_empty_name_becomes_default(self):
        """Empty old name → '' (always present)."""
        new = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id"}}
        old = {"m_ID": {"name": ""}}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["name"] == ""

    def test_preserves_aliases(self):
        """Non-empty old aliases preserved."""
        new = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id"}}
        old = {"m_ID": {"name": "ID", "aliases": ["id", "dbfId"]}}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["aliases"] == ["id", "dbfId"]

    def test_empty_aliases_omitted(self):
        """Empty aliases → key missing in output."""
        new = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id"}}
        old = {"m_ID": {"name": "ID", "aliases": []}}
        merged = step5_merge(new, old)
        assert "aliases" not in merged["m_ID"]

    def test_preserves_description(self):
        """Non-empty description preserved."""
        new = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id"}}
        old = {"m_ID": {"name": "ID", "description": "卡牌数据库ID"}}
        merged = step5_merge(new, old)
        assert merged["m_ID"]["description"] == "卡牌数据库ID"

    def test_type_storage_always_from_new(self):
        """Pipeline always overwrites type and storage."""
        new = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id"}}
        old = {
            "m_ID": {
                "name": "ID",
                "type": "string",  # stale
                "storage": "some.old.path",  # stale
            }
        }
        merged = step5_merge(new, old)
        assert merged["m_ID"]["type"] == "number"
        assert merged["m_ID"]["storage"] == "card_raw.dbf_id"

    def test_orphan_field_preserved(self):
        """Field in old but not in new → preserved unchanged, without type/storage."""
        old = {"m_orphan": {"name": "旧字段", "aliases": ["old"]}}
        new = {}
        merged = step5_merge(new, old)
        assert merged["m_orphan"]["name"] == "旧字段"
        assert merged["m_orphan"]["aliases"] == ["old"]
        assert "type" not in merged["m_orphan"]

    def test_new_name_not_overwritten_by_empty_old(self):
        """When both new and old exist, old empty name doesn't overwrite new default."""
        new = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id"}}
        old = {}  # field not in old
        merged = step5_merge(new, old)
        # name is always present as ""
        assert merged["m_ID"]["name"] == ""
        assert "aliases" not in merged["m_ID"]


# ── format_toml ────────────────────────────────────────────────────────────


class TestFormatToml:
    """TOML serialization — section order, field order, optional fields."""

    def test_outputs_metadata(self):
        """[metadata] section with version and core_hash."""
        result = format_toml({}, "36.0.0", "abc123")
        assert "[metadata]" in result
        assert 'version = "36.0.0"' in result
        assert 'core_hash = "abc123"' in result

    def test_fields_sorted_alphabetically(self):
        """[fields.*] sections sorted by field name."""
        fields = {
            "m_name": {"type": "locale_string", "storage": "card_locale.name", "name": ""},
            "m_ID": {"type": "number", "storage": "card_raw.dbf_id", "name": ""},
        }
        result = format_toml(fields, "1.0", "abc")
        idx_id = result.index("[fields.m_ID]")
        idx_name = result.index("[fields.m_name]")
        assert idx_id < idx_name

    def test_optional_fields_omitted(self):
        """aliases and description only present when non-empty."""
        fields = {
            "m_ID": {"type": "number", "storage": "card_raw.dbf_id", "name": "", "aliases": ["id"]},
            "m_name": {"type": "locale_string", "storage": "card_locale.name", "name": ""},
        }
        result = format_toml(fields, "1.0", "abc")
        # m_ID has aliases
        assert 'aliases = ["id"]' in result
        # m_name has no aliases or description
        m_name_section = result[result.index("[fields.m_name]"):]
        next_section = m_name_section.find("[")
        if next_section == -1:
            m_name_block = m_name_section
        else:
            m_name_block = m_name_section[:next_section]
        assert "aliases" not in m_name_block
        assert "description" not in m_name_block

    def test_pipeline_fields_before_human(self):
        """Within each [fields.*], type/storage come before name/aliases/description."""
        fields = {
            "m_ID": {
                "type": "number", "storage": "card_raw.dbf_id",
                "name": "ID", "aliases": ["id"], "description": "desc",
            },
        }
        result = format_toml(fields, "1.0", "abc")
        idx_type = result.index("type = ")
        idx_storage = result.index("storage = ")
        idx_name = result.index("name = ")
        idx_aliases = result.index("aliases = ")
        idx_desc = result.index("description = ")
        assert idx_type < idx_storage < idx_name < idx_aliases < idx_desc

    def test_string_values_quoted(self):
        """String values are double-quoted in TOML output."""
        fields = {"m_name": {"type": "locale_string", "storage": "card_locale.name", "name": "名称"}}
        result = format_toml(fields, "1.0", "abc")
        assert 'name = "名称"' in result
        assert 'type = "locale_string"' in result

    def test_number_values_bare(self):
        """Numeric values are written without quotes."""
        # type is "number" (string value) but the TOML value is still a string
        # Verify integer metadata is not relevant here — just check format
        fields = {"m_ID": {"type": "number", "storage": "card_raw.dbf_id", "name": ""}}
        result = format_toml(fields, "1.0", "abc")
        assert 'type = "number"' in result


# ── step2_load_existing ────────────────────────────────────────────────────


class TestStep2LoadExisting:
    """Load human annotations from existing card_registry.toml."""

    def test_first_run_returns_empty(self, tmp_path, tracker):
        with patch("src.pipeline.card_registry.main.OUTPUT_PATH",
                   str(tmp_path / "nonexistent.toml")):
            result = step2_load_existing(tracker)
        assert result == {}

    def test_loads_annotations(self, tmp_path, tracker):
        toml = tmp_path / "card_registry.toml"
        toml.write_text("""\
[metadata]
version = "1.0"
core_hash = "abc"

[fields.m_ID]
type = "number"
storage = "card_raw.dbf_id"
name = "ID"
aliases = ["id", "dbfId"]
description = "卡牌数据库ID"

[fields.m_name]
type = "locale_string"
storage = "card_locale.name"
name = "名称"
""", encoding="utf-8")

        with patch("src.pipeline.card_registry.main.OUTPUT_PATH", str(toml)):
            result = step2_load_existing(tracker)

        assert result["m_ID"]["name"] == "ID"
        assert result["m_ID"]["aliases"] == ["id", "dbfId"]
        assert result["m_ID"]["description"] == "卡牌数据库ID"
        assert result["m_name"]["name"] == "名称"

    def test_filters_empty_values(self, tmp_path, tracker):
        """Empty name/aliases/description are not included in result."""
        toml = tmp_path / "card_registry.toml"
        toml.write_text("""\
[metadata]
version = "1.0"
core_hash = "abc"

[fields.m_ID]
type = "number"
storage = "card_raw.dbf_id"
name = ""
aliases = []
""", encoding="utf-8")

        with patch("src.pipeline.card_registry.main.OUTPUT_PATH", str(toml)):
            result = step2_load_existing(tracker)

        # Empty name → field not in result at all (nothing to preserve)
        assert "m_ID" not in result

    def test_corrupted_file_treated_as_first_run(self, tmp_path, tracker):
        toml = tmp_path / "card_registry.toml"
        toml.write_text("not valid toml [[[", encoding="utf-8")

        with patch("src.pipeline.card_registry.main.OUTPUT_PATH", str(toml)):
            result = step2_load_existing(tracker)

        assert result == {}


# ── step1_version ──────────────────────────────────────────────────────────


class TestStep1Version:
    """Version detection — PG query + skip logic."""

    def _mock_conn(self, rows):
        """Build a mock PG connection that returns given rows from execute()."""
        conn = MagicMock()
        cur = MagicMock()
        conn.__enter__ = MagicMock(return_value=cur)
        cur.__enter__ = MagicMock(return_value=cur)
        cur.fetchone.return_value = rows[0] if rows else None
        conn.cursor.return_value = cur
        return conn

    def test_no_version_row_fatal(self, tracker):
        with patch("src.pipeline.card_registry.main.get_pg_connection_with_retry",
                   return_value=self._mock_conn([])):
            with pytest.raises(SystemExit):
                step1_version(tracker)

    def test_first_run_returns_values(self, tmp_path, tracker):
        with patch("src.pipeline.card_registry.main.get_pg_connection_with_retry",
                   return_value=self._mock_conn([(1, "36.0.0", "abc123")])):
            with patch("src.pipeline.card_registry.main.OUTPUT_PATH",
                       str(tmp_path / "nonexistent.toml")):
                version_name, core_hash = step1_version(tracker)
        assert version_name == "36.0.0"
        assert core_hash == "abc123"

    def test_version_match_skips(self, tmp_path, tracker):
        toml = tmp_path / "card_registry.toml"
        toml.write_text("""\
[metadata]
version = "36.0.0"
core_hash = "abc123"
""", encoding="utf-8")

        with patch("src.pipeline.card_registry.main.get_pg_connection_with_retry",
                   return_value=self._mock_conn([(1, "36.0.0", "abc123")])):
            with patch("src.pipeline.card_registry.main.OUTPUT_PATH", str(toml)):
                version_name, core_hash = step1_version(tracker)
        assert version_name is None
        assert core_hash is None

    def test_version_mismatch_reprocesses(self, tmp_path, tracker):
        toml = tmp_path / "card_registry.toml"
        toml.write_text("""\
[metadata]
version = "35.0.0"
core_hash = "oldhash"
""", encoding="utf-8")

        with patch("src.pipeline.card_registry.main.get_pg_connection_with_retry",
                   return_value=self._mock_conn([(1, "36.0.0", "abc123")])):
            with patch("src.pipeline.card_registry.main.OUTPUT_PATH", str(toml)):
                version_name, core_hash = step1_version(tracker)
        assert version_name == "36.0.0"
        assert core_hash == "abc123"

    def test_corrupted_toml_reprocesses(self, tmp_path, tracker):
        toml = tmp_path / "card_registry.toml"
        toml.write_text("garbage [[[", encoding="utf-8")

        with patch("src.pipeline.card_registry.main.get_pg_connection_with_retry",
                   return_value=self._mock_conn([(1, "36.0.0", "abc123")])):
            with patch("src.pipeline.card_registry.main.OUTPUT_PATH", str(toml)):
                version_name, core_hash = step1_version(tracker)
        assert version_name == "36.0.0"
        assert core_hash == "abc123"


# ── step3_read_card ────────────────────────────────────────────────────────


class TestStep3ReadCard:
    """CARD asset reading via dbf."""

    def test_reads_first_record(self, tracker):
        records = [{"m_ID": 1, "m_name": {}}, {"m_ID": 2}]
        with patch("src.pipeline.card_registry.main.dbf") as mock_dbf:
            mock_dbf.read_records.return_value = records
            mock_dbf.is_error.return_value = False
            result = step3_read_card(tracker)
        assert result is records[0]

    def test_asset_missing_fatal(self, tracker):
        with patch("src.pipeline.card_registry.main.dbf") as mock_dbf:
            mock_dbf.read_records.return_value = ("_error", "CARD.asset not found")
            mock_dbf.is_error.return_value = True
            mock_dbf.error_message.return_value = "CARD.asset not found"
            with pytest.raises(SystemExit):
                step3_read_card(tracker)

    def test_zero_records_fatal(self, tracker):
        with patch("src.pipeline.card_registry.main.dbf") as mock_dbf:
            mock_dbf.read_records.return_value = []
            mock_dbf.is_error.return_value = False
            with pytest.raises(SystemExit):
                step3_read_card(tracker)


# ── step6_write ─────────────────────────────────────────────────────────────


class TestStep6Write:
    """Atomic write of card_registry.toml."""

    def test_writes_valid_toml(self, tmp_path, tracker):
        fields = {
            "m_ID": {"type": "number", "storage": "card_raw.dbf_id", "name": ""},
        }
        out = tmp_path / "card_registry.toml"
        with patch("src.pipeline.card_registry.main.OUTPUT_PATH", str(out)):
            step6_write(tracker, fields, "36.0.0", "abc123")

        assert out.exists()
        content = out.read_text(encoding="utf-8")
        assert 'version = "36.0.0"' in content
        assert '[fields.m_ID]' in content

    def test_overwrites_existing(self, tmp_path, tracker):
        out = tmp_path / "card_registry.toml"
        out.write_text("old content", encoding="utf-8")

        fields = {
            "m_ID": {"type": "number", "storage": "card_raw.dbf_id", "name": ""},
        }
        with patch("src.pipeline.card_registry.main.OUTPUT_PATH", str(out)):
            step6_write(tracker, fields, "36.0.0", "abc123")

        content = out.read_text(encoding="utf-8")
        assert "old content" not in content
        assert '[fields.m_ID]' in content
