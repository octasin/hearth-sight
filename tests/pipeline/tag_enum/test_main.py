"""Tests for _build_label_tuple — locale_text tuple builder."""

import pytest

from src.pipeline.tag_enum.main import _build_label_tuple
from src.infra.locale_text import LOCALES


def make_global_txts(**overrides):
    """Build a global_txts dict with empty dicts per locale, then apply overrides.

    overrides: locale -> {global_key -> text}
    """
    base = {loc: {} for loc in LOCALES}
    for loc, entries in overrides.items():
        base[loc] = dict(entries)
    return base


class TestBuildLabelTuple:
    # ── has global_key + has translation ────────────────────────────────

    def test_all_locales_have_translation(self):
        """All 14 locales have a translation → every element uses translation."""
        key = "GLOBAL_KEY"
        expected_translations = {loc: f"TEXT_{loc}" for loc in LOCALES}
        global_txts = make_global_txts(**{loc: {key: text} for loc, text in expected_translations.items()})
        missed: dict[str, set[str]] = {}

        result = _build_label_tuple(global_txts, key, "FallbackName", missed)

        assert len(result) == 14
        for i, loc in enumerate(LOCALES):
            assert result[i] == f"TEXT_{loc}"
        assert missed == {}

    # ── has global_key but some locales missing ─────────────────────────

    def test_partial_missing_locales(self):
        """Some locales missing → those fall back to enum_name and are recorded."""
        key = "PARTIAL_KEY"
        global_txts = make_global_txts(
            enUS={key: "English"},
            zhCN={key: "中文"},
            deDE={key: "Deutsch"},
        )
        missed: dict[str, set[str]] = {}

        result = _build_label_tuple(global_txts, key, "MyEnum", missed)

        for i, loc in enumerate(LOCALES):
            if loc in ("enUS", "zhCN", "deDE"):
                assert result[i] == global_txts[loc][key]
            else:
                assert result[i] == "MyEnum"

        assert key in missed
        assert len(missed[key]) == 11  # 14 - 3
        for missing_loc in LOCALES:
            if missing_loc not in ("enUS", "zhCN", "deDE"):
                assert missing_loc in missed[key]

    def test_global_key_not_in_any_locale(self):
        """global_key exists but no locale has it → all fall back, all recorded."""
        key = "NONEXISTENT_KEY"
        global_txts = make_global_txts()
        missed: dict[str, set[str]] = {}

        result = _build_label_tuple(global_txts, key, "MyEnum", missed)

        for i in range(14):
            assert result[i] == "MyEnum"

        assert key in missed
        assert len(missed[key]) == 14

    # ── no global_key ───────────────────────────────────────────────────

    def test_no_global_key(self):
        """global_key is None → every locale uses enum_name, missed unchanged."""
        global_txts = make_global_txts()
        missed: dict[str, set[str]] = {}

        result = _build_label_tuple(global_txts, None, "MyEnum", missed)

        assert result == ("MyEnum",) * 14
        assert missed == {}

    def test_no_global_key_empty_string_key(self):
        """global_key is '' (falsy) → same as None, all fall back to enum_name."""
        global_txts = make_global_txts()
        missed: dict[str, set[str]] = {}

        result = _build_label_tuple(global_txts, "", "EnumName", missed)

        assert result == ("EnumName",) * 14
        assert missed == {}

    # ── missed accumulation ─────────────────────────────────────────────

    def test_missed_accumulates_across_calls(self):
        """missed dict accumulates from multiple _build_label_tuple calls."""
        key_a = "KEY_A"
        key_b = "KEY_B"
        global_txts = make_global_txts(enUS={key_a: "A_text", key_b: "B_text"})
        missed: dict[str, set[str]] = {}

        _build_label_tuple(global_txts, key_a, "EnumA", missed)
        _build_label_tuple(global_txts, key_b, "EnumB", missed)

        assert key_a in missed
        assert key_b in missed
        # Both should be missing 13 locales each (all except enUS)
        assert len(missed[key_a]) == 13
        assert len(missed[key_b]) == 13

    # ── empty global_txts ───────────────────────────────────────────────

    def test_empty_global_txts_raises_key_error(self):
        """Empty dict triggers KeyError — caller must provide all 14 locale keys.

        _build_label_tuple iterates LOCALES and does global_txts[loc].get(...).
        An empty dict raises KeyError on the first locale access.
        """
        missed: dict[str, set[str]] = {}
        with pytest.raises(KeyError):
            _build_label_tuple({}, "ANY_KEY", "MyEnum", missed)

    def test_empty_global_txts_all_locale_keys_present(self):
        """All locale keys present but each dict empty → all fall back to enum_name."""
        global_txts = {loc: {} for loc in LOCALES}
        missed: dict[str, set[str]] = {}

        result = _build_label_tuple(global_txts, "ANY_KEY", "MyEnum", missed)

        assert result == ("MyEnum",) * 14
        assert "ANY_KEY" in missed
        assert len(missed["ANY_KEY"]) == 14

    # ── edge cases ──────────────────────────────────────────────────────

    def test_enum_name_differs_from_translation(self):
        """Translation exists for all → enum_name never appears in output."""
        key = "EDGY"
        global_txts = {loc: {key: "Override"} for loc in LOCALES}
        missed: dict[str, set[str]] = {}

        result = _build_label_tuple(global_txts, key, "UnusedFallback", missed)

        assert result == ("Override",) * 14
        assert missed == {}
