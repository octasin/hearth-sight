"""TagRegistry——tag 索引（name/game_tag_name/aliases）校验与变更。

意图源: docs/specs/web/infra/tag_registry/spec.md（索引键 name/game_tag_name/
aliases 三源、find_tag 大小写不敏感、check/set 变更协议）。与
card_asset_registry 同构；legacy 覆盖好（含碰撞原子性/自持别名非冲突）；
_path/_index 白盒探针保留；singleton 测 import 机制空洞弃。
"""

from pathlib import Path

import pytest
import tomli_w

from src.server.infra.tag_registry import TagRegistry


def _make_tag_toml(path: Path, tags: dict) -> None:
    data = {"metadata": {"version": "1.0"}, "tags": tags}
    with open(path, "wb") as f:
        tomli_w.dump(data, f)


@pytest.fixture
def toml_path(tmp_path: Path) -> Path:
    p = tmp_path / "tag_registry.toml"
    _make_tag_toml(p, {
        "1": {"name": "法力值", "game_tag_name": "COST", "aliases": ["cost"]},
        "2": {"name": "攻击力", "game_tag_name": "ATK", "aliases": ["atk", "attack"]},
        "3": {"game_tag_name": "HEALTH", "aliases": []},
    })
    return p


@pytest.fixture
def reg(toml_path: Path) -> TagRegistry:
    r = TagRegistry()
    r._path = toml_path  # override so it reads our temp file
    return r


class TestIndexBuilding:
    def test_index_includes_name(self, reg):
        assert reg._index["法力值"] == 1

    def test_index_includes_game_tag_name(self, reg):
        assert reg._index["cost"] == 1

    def test_index_includes_aliases(self, reg):
        assert reg._index["atk"] == 2
        assert reg._index["attack"] == 2

    def test_index_all_lowercase(self, reg):
        assert reg._index["cost"] == 1
        assert "COST" not in reg._index  # index keys are always lowercase
        assert reg.find_tag("COST") == 1  # find_tag lowercases input

    def test_empty_name_not_in_index(self, reg):
        # tag 3 has no name
        assert "" not in reg._index

    def test_empty_alias_not_in_index(self, reg):
        # tag 3 has empty aliases list
        assert "" not in reg._index


class TestFindTag:
    def test_find_by_name(self, reg):
        assert reg.find_tag("法力值") == 1

    def test_find_by_alias(self, reg):
        assert reg.find_tag("attack") == 2

    def test_find_case_insensitive(self, reg):
        assert reg.find_tag("ATK") == 2

    def test_find_missing(self, reg):
        assert reg.find_tag("不存在") is None


class TestCheckName:
    def test_available(self, reg):
        assert reg.check_name("新名字") is None

    def test_conflict_with_other(self, reg):
        assert reg.check_name("法力值") == 1

    def test_self_excluded(self, reg):
        """Name owned by self is not a conflict."""
        assert reg.check_name("法力值", exclude_tag_id=1) is None

    def test_self_excluded_but_owned_by_other(self, reg):
        assert reg.check_name("法力值", exclude_tag_id=2) == 1


class TestCheckAliases:
    def test_all_available(self, reg):
        assert reg.check_aliases(["新别名1", "新别名2"]) == {}

    def test_partial_conflict(self, reg):
        conflicts = reg.check_aliases(["cost", "新别名"])
        assert conflicts == {"cost": 1}

    def test_self_excluded(self, reg):
        assert reg.check_aliases(["cost"], exclude_tag_id=1) == {}

    def test_empty_aliases(self, reg):
        assert reg.check_aliases([]) == {}


class TestSetName:
    def test_set_new_name(self, reg):
        reg.set_name(3, "生命值")
        assert reg.data["tags"]["3"]["name"] == "生命值"
        assert reg._index["生命值"] == 3

    def test_old_name_removed_from_index(self, reg):
        reg.set_name(1, "水晶")
        assert "法力值" not in reg._index
        assert reg._index["水晶"] == 1

    def test_set_same_name_no_op(self, reg):
        reg.set_name(1, "法力值")
        assert reg._index["法力值"] == 1  # unchanged

    def test_delete_name_empty_string(self, reg):
        reg.set_name(1, "")
        assert "name" not in reg.data["tags"]["1"]
        assert "法力值" not in reg._index
        assert "" not in reg._index

    def test_collision_raises(self, reg):
        with pytest.raises(ValueError, match="collides"):
            reg.set_name(3, "法力值")

    def test_collision_does_not_pollute_index(self, reg):
        with pytest.raises(ValueError):
            reg.set_name(3, "法力值")
        # Index should still point to tag 1
        assert reg._index["法力值"] == 1
        assert reg.data["tags"]["3"].get("name", "") == ""


class TestSetAliases:
    def test_set_new_aliases(self, reg):
        reg.set_aliases(3, ["hp", "health"])
        assert reg.data["tags"]["3"]["aliases"] == ["hp", "health"]
        assert reg._index["hp"] == 3
        assert reg._index["health"] == 3

    def test_old_aliases_removed(self, reg):
        reg.set_aliases(2, ["attack"])
        assert reg._index["attack"] == 2
        assert "atk" not in reg._index

    def test_reduce_to_one(self, reg):
        """Two aliases → one alias."""
        reg.set_aliases(2, ["atk"])
        assert reg.data["tags"]["2"]["aliases"] == ["atk"]
        assert reg._index["atk"] == 2
        assert "attack" not in reg._index

    def test_clear_all_aliases(self, reg):
        reg.set_aliases(1, [])
        assert reg.data["tags"]["1"]["aliases"] == []
        assert "cost" not in reg._index

    def test_collision_raises(self, reg):
        with pytest.raises(ValueError, match="collides"):
            reg.set_aliases(3, ["cost"])

    def test_collision_no_partial_index_pollution(self, reg):
        """If second alias collides, first alias must not be written."""
        with pytest.raises(ValueError):
            reg.set_aliases(3, ["hp", "cost"])
        assert "hp" not in reg._index
        assert "cost" in reg._index  # still owned by tag 1

    def test_self_alias_not_collision(self, reg):
        """Re-setting own alias is fine."""
        reg.set_aliases(1, ["cost", "mp"])
        assert reg._index["cost"] == 1
        assert reg._index["mp"] == 1


class TestReload:
    def test_reload_clears_index(self, reg, toml_path):
        reg.data  # trigger load
        assert reg._index
        # externally modify the file
        _make_tag_toml(toml_path, {
            "10": {"name": "新标签", "game_tag_name": "NEW_TAG", "aliases": ["new"]},
        })
        reg.reload()
        assert reg.find_tag("新标签") == 10
        assert reg.find_tag("法力值") is None
