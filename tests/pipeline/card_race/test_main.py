"""Tests for card_race pipeline — step_extract_sort_order."""

import logging
from pathlib import Path
from unittest.mock import patch

import pytest

from src.infra.logging import ErrorTracker
from src.pipeline.card_race.main import step_extract_sort_order


# ═══════════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════════

@pytest.fixture
def tracker():
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    return ErrorTracker(logger)


# ═══════════════════════════════════════════════════════════════════════════
# Shared mock file content builders
# ═══════════════════════════════════════════════════════════════════════════

# Real game values (2026-07-14), used in all tests for realism.
# Order from SortRaceList: UNDEAD=11, ELEMENTAL=18, MECHANICAL=17, DEMON=15,
# MURLOC=14, QUILBOAR=43, NAGA=92, BEAST=20, DRAGON=24, DRAENEI=2,
# TOTEM=21, PIRATE=23

_SORT_ARRAY_ENUMS = [
    "UNDEAD", "ELEMENTAL", "MECHANICAL", "DEMON", "MURLOC", "QUILBOAR",
    "NAGA", "BEAST", "DRAGON", "DRAENEI", "TOTEM", "PIRATE",
]

_TAG_RACE_VALUES = {  # enum name → race_id
    "INVALID": 0, "BLOODELF": 1, "DRAENEI": 2, "DWARF": 3, "GNOME": 4,
    "GOBLIN": 5, "HUMAN": 6, "NIGHTELF": 7, "OGRE": 8, "ORC": 9,
    "TAUREN": 10, "UNDEAD": 11, "WORGEN": 12, "TROLL": 13, "MURLOC": 14,
    "DEMON": 15, "SCOURGE": 16, "MECHANICAL": 17, "ELEMENTAL": 18,
    "BEAST": 20, "TOTEM": 21, "NERUBIAN": 22, "PIRATE": 23, "DRAGON": 24,
    "ALL": 26, "QUILBOAR": 43, "NAGA": 92,
}

_EXPECTED_SORT_ORDER = {  # race_id: sort_order
    11: 0, 18: 1, 17: 2, 15: 3, 14: 4, 43: 5, 92: 6,
    20: 7, 24: 8, 2: 9, 21: 10, 23: 11,
}


def _build_entity_base(arrays=None):
    """Build EntityBase.cs mock with SortRaceList containing given arrays.

    ``arrays`` is a list of strings, each a complete TAG_RACE[] assignment.
    Default: one standard 12-element array.
    """
    if arrays is None:
        enum_list = ",\n            ".join(f"TAG_RACE.{n}" for n in _SORT_ARRAY_ENUMS)
        arrays = [f"TAG_RACE[] order = new TAG_RACE[12]\n        {{\n            {enum_list}\n        }};"]

    array_code = "\n        ".join(arrays)
    return f"""public class EntityBase
{{
    public static List<TAG_RACE> SortRaceList(List<TAG_RACE> list)
    {{
        if (list.Count > 1)
        {{
            {array_code}
            list.Sort((TAG_RACE r1, TAG_RACE r2) => Array.IndexOf(order, r1).CompareTo(Array.IndexOf(order, r2)));
        }}
        return list;
    }}
}}
"""


def _build_tag_race(values=None):
    """Build TAG_RACE.cs enum from a dict of {name: race_id}.

    Default: all known values from _TAG_RACE_VALUES.
    """
    if values is None:
        values = _TAG_RACE_VALUES
    pairs = ",\n    ".join(f"{n} = {v}" for n, v in sorted(values.items(), key=lambda x: x[1]))
    return f"""public enum TAG_RACE
{{
    {pairs}
}}
"""


def _setup(tmp_path, entity_content=None, tag_race_content=None,
           include_entity=True, include_tag=True):
    """Create mock full_cs dir and return the Path."""
    full_cs = tmp_path / "full_cs"
    full_cs.mkdir()
    if include_entity and entity_content is not None:
        (full_cs / "EntityBase.cs").write_text(entity_content, encoding="utf-8")
    if include_tag and tag_race_content is not None:
        (full_cs / "TAG_RACE.cs").write_text(tag_race_content, encoding="utf-8")
    return full_cs


# ═══════════════════════════════════════════════════════════════════════════
# Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestHappyPath:
    """Normal case: both files exist, all 12 names resolve."""

    def test_returns_complete_sort_order_map(self, tracker, tmp_path):
        full_cs = _setup(tmp_path, _build_entity_base(), _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == _EXPECTED_SORT_ORDER
        assert tracker.error_count == 0

    def test_no_error_message(self, tracker, tmp_path):
        full_cs = _setup(tmp_path, _build_entity_base(), _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            step_extract_sort_order(tracker)
        assert tracker.error_count == 0


class TestEntityBaseMissing:
    """EntityBase.cs does not exist — run full_cs pipeline first."""

    def test_returns_empty_dict(self, tracker, tmp_path):
        full_cs = _setup(tmp_path, include_entity=False)
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}

    def test_reports_error(self, tracker, tmp_path):
        full_cs = _setup(tmp_path, include_entity=False)
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            step_extract_sort_order(tracker)
        assert tracker.error_count == 1

    def test_no_crash_with_missing_tag_race_too(self, tracker, tmp_path):
        """Both files missing → error on EntityBase, never reaches TAG_RACE check."""
        full_cs = _setup(tmp_path, include_entity=False, include_tag=False)
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}
        assert tracker.error_count == 1


class TestNoRegexMatch:
    """EntityBase.cs exists but the array pattern doesn't match — format changed."""

    def test_returns_empty_dict(self, tracker, tmp_path):
        entity = _build_entity_base()
        # Corrupt the array declaration: remove the new TAG_RACE[N] part
        entity = entity.replace("new TAG_RACE[12]", "  ")
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}

    def test_reports_error(self, tracker, tmp_path):
        entity = _build_entity_base()
        entity = entity.replace("TAG_RACE[] order", "var order")
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            step_extract_sort_order(tracker)
        assert tracker.error_count == 1

    def test_using_list_instead_of_array(self, tracker, tmp_path):
        """List<TAG_RACE> + .Add() pattern → no match (BattlegroundsMinionGallery format)."""
        entity = """
public class EntityBase {
    public static void Foo() {
        List<TAG_RACE> order = new List<TAG_RACE>();
        order.Add(TAG_RACE.UNDEAD);
        order.Add(TAG_RACE.BEAST);
    }
}
"""
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}
        assert tracker.error_count == 1

    def test_namespace_prefix_unexpectedly_works(self, tracker, tmp_path):
        """TAG_RACE\\.(\\w+) matches inside Hearthstone.TAG_RACE.XXX by accident.

        The regex does not anchor at word boundary, so it finds 'TAG_RACE.UNDEAD'
        within 'Hearthstone.TAG_RACE.UNDEAD'. This is tolerable since namespace
        prefix is unlikely in ilspycmd output, but worth documenting.
        """
        entity = """public class EntityBase {
    public static void Foo() {
        TAG_RACE[] order = new TAG_RACE[3] {
            Hearthstone.TAG_RACE.UNDEAD,
            Hearthstone.TAG_RACE.BEAST,
            Hearthstone.TAG_RACE.DRAGON
        };
    }
}
"""
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        # Names are extracted correctly despite the namespace prefix
        assert result == {11: 0, 20: 1, 24: 2}
        assert tracker.error_count == 0

    def test_implicit_type_new_array(self, tracker, tmp_path):
        """new[] { ... } instead of new TAG_RACE[N] { ... }."""
        entity = """public class EntityBase {
    public static void Foo() {
        TAG_RACE[] order = new[] {
            TAG_RACE.UNDEAD,
            TAG_RACE.BEAST,
        };
    }
}
"""
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}
        assert tracker.error_count == 1


class TestEmptyArrayBody:
    """Regex matches but no TAG_RACE.XXX inside the braces."""

    def test_returns_empty_dict(self, tracker, tmp_path):
        entity = """public class EntityBase {
    public static void Foo() {
        TAG_RACE[] order = new TAG_RACE[0] { };
    }
}
"""
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}

    def test_reports_error(self, tracker, tmp_path):
        entity = """public class EntityBase {
    public static void Foo() {
        TAG_RACE[] order = new TAG_RACE[0] { };
    }
}
"""
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            step_extract_sort_order(tracker)
        assert tracker.error_count == 1


class TestTagRaceCSMissing:
    """TAG_RACE.cs does not exist — cannot map enum names to race_id."""

    def test_returns_empty_dict(self, tracker, tmp_path):
        full_cs = _setup(tmp_path, _build_entity_base(), include_tag=False)
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}

    def test_reports_error(self, tracker, tmp_path):
        full_cs = _setup(tmp_path, _build_entity_base(), include_tag=False)
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            step_extract_sort_order(tracker)
        assert tracker.error_count == 1


class TestPartialEnumMatch:
    """Some names from the order array are not found in TAG_RACE.cs."""

    def test_skips_unknown_names(self, tracker, tmp_path):
        """Unknown names are excluded from result; known ones still included."""
        # Inject an unknown enum name into the order array
        modified_enums = list(_SORT_ARRAY_ENUMS)
        modified_enums.insert(3, "NO_SUCH_RACE")  # insert at position 3
        enum_list = ",\n            ".join(f"TAG_RACE.{n}" for n in modified_enums)
        entity = _build_entity_base([
            f"TAG_RACE[] order = new TAG_RACE[{len(modified_enums)}]\n        {{\n            {enum_list}\n        }};",
        ])
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        # The known 12 should all be present at their (shifted) positions
        assert result[11] == 0   # UNDEAD still at 0
        # NO_SUCH_RACE at idx=3 shifted everything after
        assert result[15] == 4   # DEMON shifted from 3 → 4
        assert result[14] == 5   # MURLOC shifted from 4 → 5
        assert 14 in result
        assert len(result) == 12  # 13 names, 12 known

    def test_all_unknown_names_returns_empty(self, tracker, tmp_path):
        """Every name in the array is absent from TAG_RACE.cs → empty result, no crash."""
        entity = _build_entity_base([
            "TAG_RACE[] order = new TAG_RACE[2] { TAG_RACE.GHOST, TAG_RACE.ALIEN };",
        ])
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}


class TestMultipleRegexMatches:
    """Multiple TAG_RACE[] = new TAG_RACE[N] { ... } patterns → error, no guessing."""

    def test_two_matches_returns_empty(self, tracker, tmp_path):
        first = "TAG_RACE[] order = new TAG_RACE[3] { TAG_RACE.UNDEAD, TAG_RACE.ELEMENTAL, TAG_RACE.MECHANICAL };"
        second = "TAG_RACE[] backup = new TAG_RACE[3] { TAG_RACE.BEAST, TAG_RACE.DRAGON, TAG_RACE.PIRATE };"
        entity = _build_entity_base([first, second])
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}

    def test_two_matches_reports_error(self, tracker, tmp_path):
        first = "TAG_RACE[] a = new TAG_RACE[1] { TAG_RACE.UNDEAD };"
        second = "TAG_RACE[] b = new TAG_RACE[1] { TAG_RACE.BEAST };"
        entity = _build_entity_base([first, second])
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            step_extract_sort_order(tracker)
        assert tracker.error_count == 1

    def test_three_matches_returns_empty(self, tracker, tmp_path):
        a1 = "TAG_RACE[] a = new TAG_RACE[1] { TAG_RACE.UNDEAD };"
        a2 = "TAG_RACE[] b = new TAG_RACE[1] { TAG_RACE.BEAST };"
        a3 = "TAG_RACE[] c = new TAG_RACE[1] { TAG_RACE.DRAGON };"
        entity = _build_entity_base([a1, a2, a3])
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {}

    def test_single_match_still_works(self, tracker, tmp_path):
        """Exactly one match → proceeds normally. Regression guard."""
        entity = _build_entity_base([
            "TAG_RACE[] order = new TAG_RACE[3] { TAG_RACE.BEAST, TAG_RACE.DRAGON, TAG_RACE.PIRATE };",
        ])
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {20: 0, 24: 1, 23: 2}
        assert tracker.error_count == 0


class TestWhitespaceVariations:
    """The regex must tolerate realistic whitespace differences in C# code."""

    def test_extra_spaces(self, tracker, tmp_path):
        entity = """public class EntityBase {
    static void F() {
        TAG_RACE[]    order   =   new   TAG_RACE[2]   {
            TAG_RACE.UNDEAD,
            TAG_RACE.BEAST
        };
    }
}
"""
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {11: 0, 20: 1}

    def test_all_on_one_line(self, tracker, tmp_path):
        entity = """public class EntityBase {
    static void F() {
        TAG_RACE[] order = new TAG_RACE[3] { TAG_RACE.DEMON, TAG_RACE.MURLOC, TAG_RACE.PIRATE };
    }
}
"""
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {15: 0, 14: 1, 23: 2}

    def test_tabs_instead_of_spaces(self, tracker, tmp_path):
        entity = """public class EntityBase {
\tstatic void F() {
\t\tTAG_RACE[]\torder\t=\tnew\tTAG_RACE[1]\t{\tTAG_RACE.DRAGON\t};
\t}
}
"""
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        assert result == {24: 0}


class TestDroppedExtraEnums:
    """TAG_RACE has values not in SortRaceList — they simply don't appear."""

    def test_extra_enum_values_not_in_array(self, tracker, tmp_path):
        """Only names in the array get sort_order; extra enums are ignored."""
        entity = _build_entity_base()  # 12 standard races
        # TAG_RACE.cs includes extra values like BLOODELF, DWARF, etc.
        full_cs = _setup(tmp_path, entity, _build_tag_race())
        with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
            result = step_extract_sort_order(tracker)
        # Result only contains the 12 races from the array
        assert len(result) == 12
        # Extra enums like BLOODELF=1 are NOT in result
        assert 1 not in result
        assert 3 not in result  # DWARF
