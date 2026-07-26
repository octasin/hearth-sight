"""Tests for CardAssetRegistry — index + name/aliases validation and mutation."""

from pathlib import Path

import pytest
import tomli_w

from src.server.infra.card_asset_registry import CardAssetRegistry


def _make_field_toml(path: Path, fields: dict) -> None:
    data = {"metadata": {"version": "1.0"}, "fields": fields}
    with open(path, "wb") as f:
        tomli_w.dump(data, f)


@pytest.fixture
def toml_path(tmp_path: Path) -> Path:
    p = tmp_path / "card_asset_registry.toml"
    _make_field_toml(p, {
        "m_ID": {"name": "编号", "type": "number", "aliases": ["id"]},
        "m_name": {"name": "名称", "type": "locale_string", "aliases": ["name", "card_name"]},
        "m_Cost": {"type": "number"},
    })
    return p


@pytest.fixture
def reg(toml_path: Path) -> CardAssetRegistry:
    r = CardAssetRegistry()
    r._path = toml_path
    return r


class TestIndexBuilding:
    def test_index_includes_name(self, reg):
        assert reg._index["编号"] == "m_ID"

    def test_index_includes_aliases(self, reg):
        assert reg._index["name"] == "m_name"
        assert reg._index["card_name"] == "m_name"

    def test_index_all_lowercase(self, reg):
        assert reg._index["id"] == "m_ID"

    def test_field_without_name_not_in_index(self, reg):
        assert "m_Cost" not in reg._index
        assert "" not in reg._index


class TestFindField:
    def test_find_by_name(self, reg):
        assert reg.find_field("编号") == "m_ID"

    def test_find_by_alias(self, reg):
        assert reg.find_field("card_name") == "m_name"

    def test_find_case_insensitive(self, reg):
        assert reg.find_field("ID") == "m_ID"

    def test_find_missing(self, reg):
        assert reg.find_field("不存在") is None


class TestCheckName:
    def test_available(self, reg):
        assert reg.check_name("新字段") is None

    def test_conflict_with_other(self, reg):
        assert reg.check_name("编号") == "m_ID"

    def test_self_excluded(self, reg):
        assert reg.check_name("编号", exclude_field="m_ID") is None

    def test_self_excluded_but_owned_by_other(self, reg):
        assert reg.check_name("编号", exclude_field="m_name") == "m_ID"


class TestCheckAliases:
    def test_all_available(self, reg):
        assert reg.check_aliases(["alias1", "alias2"]) == {}

    def test_partial_conflict(self, reg):
        conflicts = reg.check_aliases(["id", "alias_new"])
        assert conflicts == {"id": "m_ID"}

    def test_self_excluded(self, reg):
        assert reg.check_aliases(["id"], exclude_field="m_ID") == {}


class TestSetName:
    def test_set_new_name(self, reg):
        reg.set_name("m_Cost", "费用")
        assert reg.data["fields"]["m_Cost"]["name"] == "费用"
        assert reg._index["费用"] == "m_Cost"

    def test_change_existing_name(self, reg):
        reg.set_name("m_ID", "ID号")
        assert "编号" not in reg._index
        assert reg._index["id号"] == "m_ID"

    def test_set_same_name_no_op(self, reg):
        reg.set_name("m_ID", "编号")
        assert reg._index["编号"] == "m_ID"

    def test_delete_name_empty_string(self, reg):
        reg.set_name("m_ID", "")
        assert "name" not in reg.data["fields"]["m_ID"]
        assert "编号" not in reg._index
        assert "" not in reg._index

    def test_collision_raises(self, reg):
        with pytest.raises(ValueError, match="collides"):
            reg.set_name("m_Cost", "编号")

    def test_collision_does_not_pollute_index(self, reg):
        with pytest.raises(ValueError):
            reg.set_name("m_Cost", "编号")
        assert reg._index["编号"] == "m_ID"


class TestSetAliases:
    def test_set_new_aliases(self, reg):
        reg.set_aliases("m_Cost", ["cost", "mana"])
        assert reg.data["fields"]["m_Cost"]["aliases"] == ["cost", "mana"]
        assert reg._index["cost"] == "m_Cost"
        assert reg._index["mana"] == "m_Cost"

    def test_old_aliases_removed(self, reg):
        reg.set_aliases("m_name", ["name"])
        assert reg._index["name"] == "m_name"
        assert "card_name" not in reg._index

    def test_clear_all_aliases(self, reg):
        reg.set_aliases("m_ID", [])
        assert reg.data["fields"]["m_ID"]["aliases"] == []
        assert "id" not in reg._index

    def test_collision_raises(self, reg):
        with pytest.raises(ValueError, match="collides"):
            reg.set_aliases("m_Cost", ["id"])

    def test_collision_no_partial_index_pollution(self, reg):
        with pytest.raises(ValueError):
            reg.set_aliases("m_Cost", ["fresh", "id"])
        assert "fresh" not in reg._index
        assert reg._index["id"] == "m_ID"


class TestReload:
    def test_reload_clears_index(self, reg, toml_path):
        reg.data
        assert reg._index
        _make_field_toml(toml_path, {
            "m_new": {"name": "新字段", "type": "number", "aliases": ["new_field"]},
        })
        reg.reload()
        assert reg.find_field("新字段") == "m_new"
        assert reg.find_field("编号") is None


class TestModuleLevelSingleton:
    def test_singleton_exists(self):
        from src.server.infra.card_asset_registry import card_asset_registry
        assert isinstance(card_asset_registry, CardAssetRegistry)
