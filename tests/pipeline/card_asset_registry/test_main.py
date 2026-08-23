"""意图源: docs/specs/pipeline/card_asset_registry/spec.md（字段分类表/人工字段合并保留/原子写+读回守卫 W3②）。"""

from unittest.mock import patch

import pytest

from src.infra.dbf import dbf
from src.pipeline.card_asset_registry.main import (
    OUTPUT_PATH,
    step1_version,
    step2_load_existing,
    step3_read_card,
    step4_classify,
    step5_merge,
    step6_write,
)


def _patch_out(path):
    return patch("src.pipeline.card_asset_registry.main.OUTPUT_PATH", str(path))


# --- step4_classify（spec 步骤 4 类型规则表） ---


def test_classify_locale_string(tracker):
    raw = {"m_name": {"m_locValues": ["Fireball"], "m_locId": 0}}
    assert step4_classify(raw, tracker)["m_name"]["type"] == "locale_string"


def test_classify_event_int_is_string(tracker):
    # Event 结尾的 int：管道已在 card_asset_data 转为事件名 → string
    raw = {"m_craftingEvent": 123}
    assert step4_classify(raw, tracker)["m_craftingEvent"]["type"] == "string"


def test_classify_int_is_number(tracker):
    assert step4_classify({"m_cardTextBuilderType": 4}, tracker)["m_cardTextBuilderType"]["type"] == "number"


def test_classify_str_is_string(tracker):
    assert step4_classify({"m_artistName": "Some Artist"}, tracker)["m_artistName"]["type"] == "string"


# --- step5_merge（spec 步骤 5：type 管道覆盖；name/aliases/description 保留非空） ---


def test_merge_new_field_defaults():
    merged = step5_merge({"m_ID": {"type": "number"}}, {})
    assert merged["m_ID"]["name"] == ""
    assert "aliases" not in merged["m_ID"]
    assert "description" not in merged["m_ID"]


def test_merge_preserves_nonempty_human_fields():
    old = {"m_ID": {"name": "ID", "aliases": ["id", "dbfId"], "description": "卡牌数据库ID"}}
    merged = step5_merge({"m_ID": {"type": "number"}}, old)
    assert merged["m_ID"]["name"] == "ID"
    assert merged["m_ID"]["aliases"] == ["id", "dbfId"]
    assert merged["m_ID"]["description"] == "卡牌数据库ID"


def test_merge_empty_values_omitted():
    old = {"m_ID": {"name": "", "aliases": [], "description": ""}}
    merged = step5_merge({"m_ID": {"type": "number"}}, old)
    assert merged["m_ID"]["name"] == ""
    assert "aliases" not in merged["m_ID"]
    assert "description" not in merged["m_ID"]


def test_merge_type_always_from_pipeline():
    old = {"m_ID": {"name": "ID", "type": "string"}}
    assert step5_merge({"m_ID": {"type": "number"}}, old)["m_ID"]["type"] == "number"


def test_merge_orphan_field_preserved_unchanged():
    old = {"m_orphan": {"name": "旧字段", "aliases": ["old"]}}
    merged = step5_merge({}, old)
    assert merged["m_orphan"] == {"name": "旧字段", "aliases": ["old"]}  # 无 type——CARD asset 已无此字段


def test_merge_pipeline_overwrites_type_but_not_name():
    merged = step5_merge({"m_ID": {"type": "number"}}, {"m_ID": {"type": "string", "name": "ID"}})
    assert merged["m_ID"] == {"type": "number", "name": "ID"}


# --- step2_load_existing（spec 步骤 2：提取人工标注） ---


def test_load_existing_first_run_empty(tmp_path, tracker):
    with _patch_out(tmp_path / "nonexistent.toml"):
        assert step2_load_existing(tracker) == {}


def test_load_existing_extracts_annotations(tmp_path, tracker):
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
    with _patch_out(toml):
        result = step2_load_existing(tracker)
    assert result["m_ID"]["name"] == "ID"
    assert result["m_ID"]["aliases"] == ["id", "dbfId"]
    assert result["m_name"]["type"] == "locale_string"


def test_load_existing_filters_empty_values(tmp_path, tracker):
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
    with _patch_out(toml):
        result = step2_load_existing(tracker)
    assert result["m_ID"] == {"type": "number"}


def test_load_existing_corrupted_fatal(tmp_path, tracker):
    toml = tmp_path / "card_asset_registry.toml"
    toml.write_text("not valid toml [[[", encoding="utf-8")
    with _patch_out(toml):
        with pytest.raises(SystemExit):
            step2_load_existing(tracker)


# --- step1_version（spec 步骤 1：metadata 匹配 → 跳过） ---


def test_version_no_version_fatal(tracker):
    with patch("src.pipeline.card_asset_registry.main.get_current_version",
               side_effect=SystemExit(1)):
        with pytest.raises(SystemExit):
            step1_version(tracker)


def test_version_first_run_returns_values(tmp_path, tracker):
    with patch("src.pipeline.card_asset_registry.main.get_current_version",
               return_value=("36.0.0", "abc123")), \
         _patch_out(tmp_path / "nonexistent.toml"):
        assert step1_version(tracker) == ("36.0.0", "abc123")


def test_version_match_returns_none_to_skip(tmp_path, tracker):
    toml = tmp_path / "card_asset_registry.toml"
    toml.write_text('[metadata]\nversion = "36.0.0"\ncore_hash = "abc123"\n', encoding="utf-8")
    with patch("src.pipeline.card_asset_registry.main.get_current_version",
               return_value=("36.0.0", "abc123")), _patch_out(toml):
        assert step1_version(tracker) == (None, None)  # None = 编排层跳过


def test_version_mismatch_reprocesses(tmp_path, tracker):
    toml = tmp_path / "card_asset_registry.toml"
    toml.write_text('[metadata]\nversion = "35.0.0"\ncore_hash = "oldhash"\n', encoding="utf-8")
    with patch("src.pipeline.card_asset_registry.main.get_current_version",
               return_value=("36.0.0", "abc123")), _patch_out(toml):
        assert step1_version(tracker) == ("36.0.0", "abc123")


def test_version_corrupted_toml_reprocesses(tmp_path, tracker):
    toml = tmp_path / "card_asset_registry.toml"
    toml.write_text("garbage [[", encoding="utf-8")
    with patch("src.pipeline.card_asset_registry.main.get_current_version",
               return_value=("36.0.0", "abc123")), _patch_out(toml):
        assert step1_version(tracker) == ("36.0.0", "abc123")


# --- step3_read_card（spec 步骤 3：取第一条；缺失/空 → fatal） ---


def test_read_card_returns_first_record(tracker):
    records = [{"m_ID": 1, "m_name": {}}, {"m_ID": 2}]
    with patch.object(dbf, "read_records", return_value=records):
        assert step3_read_card(tracker) is records[0]


def test_read_card_fatal_on_asset_error(tracker):
    with patch.object(dbf, "read_records", return_value=dbf._err("CARD.asset not found")):
        with pytest.raises(SystemExit):
            step3_read_card(tracker)


def test_read_card_fatal_on_zero_records(tracker):
    with patch.object(dbf, "read_records", return_value=[]):
        with pytest.raises(SystemExit):
            step3_read_card(tracker)


# --- step6_write（spec 步骤 6：原子写 + 读回守卫） ---


def test_write_produces_valid_toml(tmp_path, tracker):
    out = tmp_path / "card_asset_registry.toml"
    with _patch_out(out):
        step6_write(tracker, {"m_ID": {"type": "number", "name": ""}}, "36.0.0", "abc123")
    content = out.read_text(encoding="utf-8")
    assert 'version = "36.0.0"' in content
    assert '[fields.m_ID]' in content


def test_write_human_fields_survive_round_trip(tmp_path, tracker):
    out = tmp_path / "card_asset_registry.toml"
    out.write_text("""\
[fields.m_ID]
type = "number"
name = "ID"
aliases = ["dbfId"]
""", encoding="utf-8")
    fields = {"m_ID": {"type": "number", "name": "ID", "aliases": ["dbfId"]}}
    with _patch_out(out):
        step6_write(tracker, fields, "36.0.0", "abc123")
    import tomllib
    parsed = tomllib.loads(out.read_text(encoding="utf-8"))
    assert parsed["fields"]["m_ID"]["name"] == "ID"
    assert parsed["fields"]["m_ID"]["aliases"] == ["dbfId"]


def test_write_guard_fatal_leaves_live_file_untouched(tmp_path, tracker):
    out = tmp_path / "card_asset_registry.toml"
    baseline = """\
[fields.m_ID]
type = "number"
name = "ID"
"""
    out.write_text(baseline, encoding="utf-8")
    # 新写入完全丢失 m_ID（人工字段非空值丢失）→ 守卫 fatal
    with _patch_out(out):
        with pytest.raises(SystemExit):
            step6_write(tracker, {"m_other": {"type": "string", "name": ""}}, "36.0.0", "abc123")
    assert out.read_text(encoding="utf-8") == baseline  # 活文件原地未动
    assert not out.with_suffix(".tmp").exists()          # tmp 已清理


def test_write_overwrites_existing(tmp_path, tracker):
    out = tmp_path / "card_asset_registry.toml"
    out.write_text("old content", encoding="utf-8")
    with _patch_out(out):
        step6_write(tracker, {"m_ID": {"type": "number", "name": ""}}, "36.0.0", "abc123")
    content = out.read_text(encoding="utf-8")
    assert "old content" not in content
    assert '[fields.m_ID]' in content
