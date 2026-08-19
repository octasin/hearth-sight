"""Tests for SetRegistry — read methods via white-box injection, write via mock PG."""

from unittest.mock import MagicMock, patch

import pytest

from src.server.infra.set_registry import SetRegistry

# ── test data ──────────────────────────────────────────────────────────────────

_SAMPLE_ROWS = [
    {
        "set_id": 3, "enum_name": "EXPERT1", "is_wild": False, "is_standard": False,
        "release_order": 3, "is_collectible": True, "is_expansion": False,
        "craftable_when_wild": True, "set_filter_event": "", "standard_event": "",
    },
    {
        "set_id": 4, "enum_name": "HOF", "is_wild": True, "is_standard": False,
        "release_order": 4, "is_collectible": False, "is_expansion": False,
        "craftable_when_wild": False, "set_filter_event": "", "standard_event": "",
    },
    {
        "set_id": 17, "enum_name": None, "is_wild": False, "is_standard": False,
        "release_order": 9, "is_collectible": True, "is_expansion": False,
        "craftable_when_wild": False, "set_filter_event": "", "standard_event": "",
    },
]

_SAMPLE_NAMES = {
    3: {"zhCN": "经典", "enUS": "Classic", "jaJP": "クラシック"},
    4: {"zhCN": "荣誉室", "enUS": "Hall of Fame", "jaJP": "名誉の殿堂"},
    # 17 has no tag_enum entry (NULL enum_name + missing from names)
}


def _build_reg(data: list[dict] | None = None,
               names: dict[int, dict[str, str]] | None = None) -> SetRegistry:
    """Build a pre-loaded SetRegistry with test data injected."""
    rows = data if data is not None else _SAMPLE_ROWS
    name_data = names if names is not None else _SAMPLE_NAMES

    r = SetRegistry()
    r._by_id = {d["set_id"]: dict(d) for d in rows}
    r._by_enum = {d["enum_name"]: d["set_id"] for d in rows if d["enum_name"]}
    r._order = [d["set_id"] for d in rows]
    r._names = dict(name_data)

    by_name: dict[str, dict[str, int]] = {}
    for sid, locale_dict in name_data.items():
        for loc, text in locale_dict.items():
            if not text:
                continue
            key = text.lower()
            idx = by_name.setdefault(loc, {})
            if key not in idx:
                idx[key] = sid
    r._by_name = by_name
    r._loaded = True
    return r


# ── read tests ─────────────────────────────────────────────────────────────────


class TestGet:
    def test_existing(self):
        reg = _build_reg()
        row = reg.get(3)
        assert row is not None
        assert row["enum_name"] == "EXPERT1"
        assert row["is_standard"] is False

    def test_nonexistent(self):
        reg = _build_reg()
        assert reg.get(999) is None


class TestFindByEnum:
    def test_existing(self):
        reg = _build_reg()
        assert reg.find_by_enum("EXPERT1") == 3

    def test_nonexistent(self):
        reg = _build_reg()
        assert reg.find_by_enum("NONEXIST") is None

    def test_null_enum_not_indexed(self):
        reg = _build_reg()
        assert reg.find_by_enum("None") is None
        assert reg.get(17) is not None  # row exists but enum_name is None


class TestFindByName:
    def test_zhcn_default(self):
        reg = _build_reg()
        assert reg.find_by_name("经典") == 3

    def test_enus_default(self):
        reg = _build_reg()
        assert reg.find_by_name("Classic") == 3

    def test_case_insensitive(self):
        reg = _build_reg()
        assert reg.find_by_name("classic") == 3
        assert reg.find_by_name("CLASSIC") == 3

    def test_nonexistent(self):
        reg = _build_reg()
        assert reg.find_by_name("不存在的系列") is None

    def test_specific_locale(self):
        reg = _build_reg()
        assert reg.find_by_name("クラシック", "jaJP") == 3
        assert reg.find_by_name("名誉の殿堂", "jaJP") == 4

    def test_wrong_locale_misses(self):
        """jaJP text should not match when searching enUS."""
        reg = _build_reg()
        assert reg.find_by_name("クラシック", "enUS") is None
        assert reg.find_by_name("Classic", "jaJP") is None

    def test_unknown_locale(self):
        reg = _build_reg()
        assert reg.find_by_name("Classic", "xxXX") is None

    def test_no_names_for_set(self):
        """set 17 has no tag_enum entry — should not appear in _by_name."""
        reg = _build_reg()
        assert reg.find_by_name("") is None


class TestName:
    def test_full_dict(self):
        reg = _build_reg()
        n = reg.name(3)
        assert n["zhCN"] == "经典"
        assert n["enUS"] == "Classic"
        assert n["jaJP"] == "クラシック"

    def test_specific_locale(self):
        reg = _build_reg()
        assert reg.name(3, "zhCN") == "经典"
        assert reg.name(3, "jaJP") == "クラシック"
        assert reg.name(3, "xxXX") == ""

    def test_nonexistent_set(self):
        reg = _build_reg()
        assert reg.name(999) == {}
        assert reg.name(999, "zhCN") == ""

    def test_no_tag_enum_entry(self):
        """set 17 has no s_cardSetNames label."""
        reg = _build_reg()
        assert reg.name(17) == {}
        assert reg.name(17, "zhCN") == ""

    def test_returns_copy(self):
        reg = _build_reg()
        n1 = reg.name(3)
        n1["zhCN"] = "corrupted"
        assert reg.name(3)["zhCN"] == "经典"


class TestAll:
    def test_returns_all_sorted_by_order(self):
        reg = _build_reg()
        sets = reg.all()
        assert len(sets) == 3
        assert [s["set_id"] for s in sets] == [3, 4, 17]

    def test_returns_copies(self):
        reg = _build_reg()
        sets = reg.all()
        sets[0]["is_wild"] = True
        assert reg.get(3)["is_wild"] is False


class TestLenContains:
    def test_len(self):
        reg = _build_reg()
        assert len(reg) == 3

    def test_contains(self):
        reg = _build_reg()
        assert 3 in reg
        assert 999 not in reg


# ── empty set ──────────────────────────────────────────────────────────────────


class TestEmpty:
    def test_empty_get(self):
        reg = _build_reg([])
        assert reg.get(1) is None

    def test_empty_len(self):
        reg = _build_reg([])
        assert len(reg) == 0

    def test_empty_all(self):
        reg = _build_reg([])
        assert reg.all() == []

    def test_empty_name(self):
        reg = _build_reg([])
        assert reg.name(1) == {}

    def test_empty_find_by_enum(self):
        reg = _build_reg([])
        assert reg.find_by_enum("X") is None

    def test_empty_find_by_name(self):
        reg = _build_reg([])
        assert reg.find_by_name("X") is None


# ── write tests (mock PG) ──────────────────────────────────────────────────────


class TestUpdateBool:
    def test_sets_is_wild_true(self):
        reg = _build_reg()
        with patch("src.server.infra.set_registry.connect") as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_cursor.rowcount = 1
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            reg.set_wild(3, True)

            mock_cursor.execute.assert_called_once_with(
                "UPDATE set_registry SET is_wild = %s WHERE set_id = %s",
                (True, 3),
            )
            mock_conn.commit.assert_called_once()
            mock_conn.close.assert_called_once()
            assert reg.get(3)["is_wild"] is True

    def test_sets_is_standard_false(self):
        reg = _build_reg()
        reg._by_id[3]["is_standard"] = True

        with patch("src.server.infra.set_registry.connect") as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_cursor.rowcount = 1
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            reg.set_standard(3, False)

            assert reg.get(3)["is_standard"] is False

    def test_pg_failure_does_not_update_cache(self):
        reg = _build_reg()
        with patch("src.server.infra.set_registry.connect") as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_cursor.rowcount = 1
            mock_conn.cursor.return_value = mock_cursor
            mock_conn.commit.side_effect = RuntimeError("PG down")
            mock_connect.return_value = mock_conn

            with pytest.raises(RuntimeError):
                reg.set_wild(3, True)

            assert reg.get(3)["is_wild"] is False

    def test_nonexistent_set_raises(self):
        reg = _build_reg()
        with patch("src.server.infra.set_registry.connect") as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_cursor.rowcount = 0
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn

            with pytest.raises(KeyError, match="set_id 999 not found"):
                reg.set_wild(999, True)


# ── reload ─────────────────────────────────────────────────────────────────────


class TestReload:
    def test_reload_resets_and_refills(self):
        reg = _build_reg()
        original_get = reg.get(3)
        assert original_get["enum_name"] == "EXPERT1"

        # Inject new data via _load mocking
        new_rows = [{
            "set_id": 99, "enum_name": "NEWSET", "is_wild": True, "is_standard": True,
            "release_order": 1, "is_collectible": True, "is_expansion": False,
            "craftable_when_wild": False, "set_filter_event": "", "standard_event": "",
        }]
        new_names = {99: {"zhCN": "新系列", "enUS": "New Set"}}

        with patch.object(reg, "_load") as mock_load:
            def _fake_load():
                r2 = _build_reg(new_rows, new_names)
                reg._by_id = r2._by_id
                reg._by_enum = r2._by_enum
                reg._by_name = r2._by_name
                reg._order = r2._order
                reg._names = r2._names
                reg._loaded = True
            mock_load.side_effect = _fake_load

            reg.reload()

            assert len(reg) == 1
            assert reg.get(3) is None
            assert reg.get(99)["enum_name"] == "NEWSET"


# ── singleton ──────────────────────────────────────────────────────────────────


class TestModuleLevelSingleton:
    def test_singleton_exists(self):
        from src.server.infra.set_registry import set_registry
        assert isinstance(set_registry, SetRegistry)

    def test_singleton_is_same_instance(self):
        from src.server.infra.set_registry import set_registry as s1
        from src.server.infra.set_registry import set_registry as s2
        assert s1 is s2
