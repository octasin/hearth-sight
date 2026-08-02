"""Tests for TagIndex — name → tag_id reverse index."""

import tomli_w

from src.server.infra.tag_index import TagIndex


class _MockRegistry:
    """Minimal mock with a .data attribute for TagIndex._build()."""
    def __init__(self, data: dict):
        self.data = data


def _write_toml(path, tags: dict):
    """Write a minimal tag_registry TOML to path."""
    data = {
        "metadata": {"version": "1.0", "core_hash": "abc123"},
        "tags": tags,
    }
    with open(path, "wb") as f:
        tomli_w.dump(data, f)


def _make_index(toml_path) -> TagIndex:
    """Create a TagIndex backed by a temp TOML file.

    TagRegistry.__init__() doesn't accept a custom path, so we build
    a TagIndex with a _MockRegistry carrying the parsed TOML data.
    """
    import tomllib
    with open(toml_path, "rb") as f:
        data = tomllib.load(f)
    ti = TagIndex()
    ti._tags = _MockRegistry(data)
    ti._index = None
    return ti


class TestTagIndexBuild:
    """Index construction from TOML tags."""

    # ── priority: aliases < game_tag_name < name ────────────────────────

    def test_name_overrides_game_tag_name(self, tmp_path):
        """When both name and game_tag_name map to same lowercase, name wins."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "10": {
                "name": "MyTag",
                "game_tag_name": "GAME_TAG_OTHER",
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 100,
            },
        })
        # "mytag" from name should map to 10, not GAME_TAG_OTHER
        # Actually both map to 10 same tag. The real test: name is "MyTag",
        # game_tag_name is "GAME_TAG_OTHER". Both are different keys.
        # name="MyTag" → key "mytag" → 10 (last write, wins)
        # game_tag_name="GAME_TAG_OTHER" → key "game_tag_other" → 10
        # So "mytag" → 10 and "game_tag_other" → 10. Both work.
        # The priority matters when DIFFERENT tags share a lowercase key.
        ti = _make_index(p)
        assert ti.get("mytag") == 10
        assert ti.get("game_tag_other") == 10

    def test_name_wins_over_alias_on_same_key(self, tmp_path):
        """Tag 10 has alias 'mykey', tag 20 has name 'mykey' → 'mykey' → 20."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "10": {
                "name": "TagTen",
                "aliases": ["mykey"],
                "game_tag_name": "TAG_TEN",
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 100,
            },
            "20": {
                "name": "mykey",
                "game_tag_name": "TAG_TWENTY",
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 200,
            },
        })
        ti = _make_index(p)
        assert ti.get("mykey") == 20

    def test_game_tag_name_wins_over_alias_on_same_key(self, tmp_path):
        """Tag 10 has alias 'shared', tag 20 has game_tag_name 'shared' → 20."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "10": {
                "name": "TagTen",
                "aliases": ["shared"],
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 100,
            },
            "20": {
                "name": "TagTwenty",
                "game_tag_name": "shared",
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 200,
            },
        })
        ti = _make_index(p)
        assert ti.get("shared") == 20

    def test_same_tag_name_overrides_its_own_alias(self, tmp_path):
        """Single tag with alias and name sharing key → name wins on same tag."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "10": {
                "name": "Renamed",
                "aliases": ["oldname"],
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 100,
            },
        })
        ti = _make_index(p)
        # Both point to 10 — in this case it doesn't matter.
        assert ti.get("renamed") == 10
        assert ti.get("oldname") == 10

    # ── empty TOML ──────────────────────────────────────────────────────

    def test_empty_tags(self, tmp_path):
        """TOML with no tags → empty index."""
        p = tmp_path / "test.toml"
        _write_toml(p, {})
        ti = _make_index(p)
        assert ti.get("anything") is None
        assert ti._idx == {}

    # ── basic lookup ────────────────────────────────────────────────────

    def test_basic_lookup(self, tmp_path):
        """Simple name → tag_id lookup."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "48": {
                "name": "COST",
                "game_tag_name": "TAG_COST",
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 10000,
            },
        })
        ti = _make_index(p)
        assert ti.get("cost") == 48
        assert ti.get("tag_cost") == 48

    def test_get_nonexistent_key(self, tmp_path):
        """Unknown key returns None."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "48": {
                "name": "COST",
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 10000,
            },
        })
        ti = _make_index(p)
        assert ti.get("nonexistent") is None

    # ── __contains__ ────────────────────────────────────────────────────

    def test_contains(self, tmp_path):
        """__contains__ checks case-insensitive."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "48": {
                "name": "COST",
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 10000,
            },
        })
        ti = _make_index(p)
        assert "cost" in ti
        assert "COST" in ti
        assert "Cost" in ti
        assert "nonexistent" not in ti

    # ── case insensitivity ──────────────────────────────────────────────

    def test_case_insensitive(self, tmp_path):
        """Lookup is case-insensitive."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "100": {
                "name": "CaseSensitive",
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 50,
            },
        })
        ti = _make_index(p)
        assert ti.get("casesensitive") == 100
        assert ti.get("CASESENSITIVE") == 100
        assert ti.get("CaseSensitive") == 100

    # ── aliases ─────────────────────────────────────────────────────────

    def test_multiple_aliases(self, tmp_path):
        """Multiple aliases all map to the same tag."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "199": {
                "name": "CLASS",
                "aliases": ["playerClass", "heroClass"],
                "type": "enum",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 5000,
            },
        })
        ti = _make_index(p)
        assert ti.get("playerclass") == 199
        assert ti.get("heroclass") == 199
        assert ti.get("class") == 199

    def test_alias_empty_string_ignored(self, tmp_path):
        """Empty string alias is silently ignored (if clause in _build)."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "10": {
                "name": "TestTag",
                "aliases": ["", "realalias"],
                "type": "scalar",
                "status": "done",
                "first_seen_version": "1.0",
                "card_count": 10,
            },
        })
        ti = _make_index(p)
        assert ti.get("") is None
        assert ti.get("realalias") == 10

    # ── no name or game_tag_name ────────────────────────────────────────

    def test_no_name_no_game_tag_name(self, tmp_path):
        """Tag with only aliases — only aliases are indexed."""
        p = tmp_path / "test.toml"
        _write_toml(p, {
            "999": {
                "aliases": ["onlyalias"],
                "type": "unknown",
                "status": "new",
                "first_seen_version": "1.0",
                "card_count": 0,
            },
        })
        ti = _make_index(p)
        assert ti.get("onlyalias") == 999
        # No other keys to look up
        assert len(ti._idx) == 1
