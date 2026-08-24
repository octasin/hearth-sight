"""意图源: docs/specs/pipeline/card_race/spec.md（m_isRaceTagId 过滤/SortRaceList 抽取规则与失败降级/写入验证）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.dbf import dbf
from src.pipeline.card_race.main import (
    step_check_version,
    step_extract_sort_order,
    step_load_dbf,
    step_write,
    step_write_meta,
)


def _conn():
    return MagicMock()


def _cursor(conn):
    return conn.cursor.return_value.__enter__.return_value


# 真实游戏值（2026-07-14，SortRaceList 顺序与 TAG_RACE 枚举）
_SORT_ARRAY_ENUMS = [
    "UNDEAD", "ELEMENTAL", "MECHANICAL", "DEMON", "MURLOC", "QUILBOAR",
    "NAGA", "BEAST", "DRAGON", "DRAENEI", "TOTEM", "PIRATE",
]
_TAG_RACE_VALUES = {
    "INVALID": 0, "BLOODELF": 1, "DRAENEI": 2, "DWARF": 3, "GNOME": 4,
    "GOBLIN": 5, "HUMAN": 6, "NIGHTELF": 7, "OGRE": 8, "ORC": 9,
    "TAUREN": 10, "UNDEAD": 11, "WORGEN": 12, "TROLL": 13, "MURLOC": 14,
    "DEMON": 15, "SCOURGE": 16, "MECHANICAL": 17, "ELEMENTAL": 18,
    "BEAST": 20, "TOTEM": 21, "NERUBIAN": 22, "PIRATE": 23, "DRAGON": 24,
    "ALL": 26, "QUILBOAR": 43, "NAGA": 92,
}
_EXPECTED_SORT_ORDER = {11: 0, 18: 1, 17: 2, 15: 3, 14: 4, 43: 5, 92: 6,
                        20: 7, 24: 8, 2: 9, 21: 10, 23: 11}


def _build_entity_base(arrays=None):
    if arrays is None:
        enum_list = ",\n            ".join(f"TAG_RACE.{n}" for n in _SORT_ARRAY_ENUMS)
        arrays = [f"TAG_RACE[] order = new TAG_RACE[12]\n        {{\n            {enum_list}\n        }};"]
    return f"""public class EntityBase
{{
    public static List<TAG_RACE> SortRaceList(List<TAG_RACE> list)
    {{
        if (list.Count > 1)
        {{
            {"\n        ".join(arrays)}
            list.Sort((TAG_RACE r1, TAG_RACE r2) => Array.IndexOf(order, r1).CompareTo(Array.IndexOf(order, r2)));
        }}
        return list;
    }}
}}
"""


def _build_tag_race(values=None):
    values = values or _TAG_RACE_VALUES
    pairs = ",\n    ".join(f"{n} = {v}" for n, v in sorted(values.items(), key=lambda x: x[1]))
    return f"public enum TAG_RACE\n{{\n    {pairs}\n}}\n"


def _full_cs(tmp_path, entity=None, tag_race=None):
    full_cs = tmp_path / "full_cs"
    full_cs.mkdir(exist_ok=True)  # 同测试内多次换文件重萃取
    if entity is not None:
        (full_cs / "EntityBase.cs").write_text(entity, encoding="utf-8")
    if tag_race is not None:
        (full_cs / "TAG_RACE.cs").write_text(tag_race, encoding="utf-8")
    return full_cs


def _extract(tmp_path, tracker, entity=None, tag_race=None):
    full_cs = _full_cs(tmp_path, entity, tag_race)
    with patch("src.pipeline.card_race.main.FULL_CS", full_cs):
        return step_extract_sort_order(tracker)


# --- step_check_version（spec 步骤 1） ---


def test_check_version_first_run_returns_false(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = None
    assert step_check_version(conn, "v1", "abc", tracker) is False


def test_check_version_match_returns_true(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = ("v1", "abc")
    assert step_check_version(conn, "v1", "abc", tracker) is True


def test_check_version_name_mismatch_returns_false(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = ("v1", "abc")
    assert step_check_version(conn, "v2", "abc", tracker) is False


def test_check_version_hash_mismatch_returns_false(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = ("v1", "abc")
    assert step_check_version(conn, "v1", "xyz", tracker) is False


# --- step_load_dbf（spec 步骤 2：m_isRaceTagId=0 跳过；dbf 失败 fatal） ---


def test_load_dbf_filters_is_race_tag_zero(tracker):
    records = [
        {"m_ID": 1, "m_isRaceTagId": 185},
        {"m_ID": 2, "m_isRaceTagId": 0},
        {"m_ID": 3},  # 缺字段视同 0（TAG_NOT_SET）
    ]
    with patch.object(dbf, "read_records", return_value=records):
        assert step_load_dbf(tracker) == [{"m_ID": 1, "m_isRaceTagId": 185}]


def test_load_dbf_fatal_on_error(tracker):
    with patch.object(dbf, "read_records", return_value=dbf._err("asset missing")):
        with pytest.raises(SystemExit):
            step_load_dbf(tracker)


# --- step_extract_sort_order（spec 步骤 3：抽取规则与失败降级） ---


def test_extract_complete_sort_order_map(tracker, tmp_path):
    result = _extract(tmp_path, tracker, _build_entity_base(), _build_tag_race())
    assert result == _EXPECTED_SORT_ORDER
    assert tracker.error_count == 0


def test_extract_entity_base_missing_degrades(tracker, tmp_path):
    result = _extract(tmp_path, tracker, entity=None, tag_race=_build_tag_race())
    assert result == {}
    assert tracker.error_count == 1


def test_extract_both_files_missing_single_error(tracker, tmp_path):
    result = _extract(tmp_path, tracker)
    assert result == {}
    assert tracker.error_count == 1  # EntityBase 先失败，不到 TAG_RACE 检查


def test_extract_no_array_match_degrades(tracker, tmp_path):
    entity = _build_entity_base().replace("new TAG_RACE[12]", "  ")
    result = _extract(tmp_path, tracker, entity, _build_tag_race())
    assert result == {}
    assert tracker.error_count == 1


def test_extract_list_pattern_does_not_match(tracker, tmp_path):
    """List<TAG_RACE>.Add() 形态（BattlegroundsMinionGallery）不得误配。"""
    entity = """public class EntityBase {
    public static void Foo() {
        List<TAG_RACE> order = new List<TAG_RACE>();
        order.Add(TAG_RACE.UNDEAD);
        order.Add(TAG_RACE.BEAST);
    }
}
"""
    result = _extract(tmp_path, tracker, entity, _build_tag_race())
    assert result == {}
    assert tracker.error_count == 1


def test_extract_implicit_array_type_no_match(tracker, tmp_path):
    entity = """public class EntityBase {
    public static void Foo() {
        TAG_RACE[] order = new[] { TAG_RACE.UNDEAD, TAG_RACE.BEAST };
    }
}
"""
    result = _extract(tmp_path, tracker, entity, _build_tag_race())
    assert result == {}
    assert tracker.error_count == 1


def test_extract_empty_array_body_degrades(tracker, tmp_path):
    entity = "public class E { void F() { TAG_RACE[] o = new TAG_RACE[0] { }; } }"
    result = _extract(tmp_path, tracker, entity, _build_tag_race())
    assert result == {}
    assert tracker.error_count == 1


def test_extract_tag_race_cs_missing_degrades(tracker, tmp_path):
    result = _extract(tmp_path, tracker, _build_entity_base(), tag_race=None)
    assert result == {}
    assert tracker.error_count == 1


def test_extract_skips_unknown_enum_names(tracker, tmp_path):
    modified = list(_SORT_ARRAY_ENUMS)
    modified.insert(3, "NO_SUCH_RACE")
    entity = _build_entity_base([
        f"TAG_RACE[] order = new TAG_RACE[{len(modified)}] {{ "
        + ", ".join(f"TAG_RACE.{n}" for n in modified) + " };",
    ])
    full_cs = _full_cs(tmp_path, entity, _build_tag_race())
    with patch("src.pipeline.card_race.main.FULL_CS", full_cs), \
         patch.object(tracker, "warn") as warn_mock:
        result = step_extract_sort_order(tracker)
    assert result[11] == 0
    assert result[15] == 4  # 未知名占据 idx=3，后续顺移
    assert len(result) == 12
    warn_mock.assert_called_once()  # spec warn 级：抽取名在 TAG_RACE.cs 找不到


def test_extract_all_names_unknown_returns_empty(tracker, tmp_path):
    entity = _build_entity_base([
        "TAG_RACE[] order = new TAG_RACE[2] { TAG_RACE.GHOST, TAG_RACE.ALIEN };",
    ])
    assert _extract(tmp_path, tracker, entity, _build_tag_race()) == {}


def test_extract_multiple_matches_refuses_to_guess(tracker, tmp_path):
    """多处匹配 → error 全降级（spec：唯一出现系人工确认，硬防御不猜，2026-07-14 定案）。"""
    entity = _build_entity_base([
        "TAG_RACE[] a = new TAG_RACE[1] { TAG_RACE.UNDEAD };",
        "TAG_RACE[] b = new TAG_RACE[1] { TAG_RACE.BEAST };",
    ])
    result = _extract(tmp_path, tracker, entity, _build_tag_race())
    assert result == {}
    assert tracker.error_count == 1


def test_extract_single_match_regression(tracker, tmp_path):
    entity = _build_entity_base([
        "TAG_RACE[] order = new TAG_RACE[3] { TAG_RACE.BEAST, TAG_RACE.DRAGON, TAG_RACE.PIRATE };",
    ])
    result = _extract(tmp_path, tracker, entity, _build_tag_race())
    assert result == {20: 0, 24: 1, 23: 2}
    assert tracker.error_count == 0


def test_extract_whitespace_variations(tracker, tmp_path):
    entity = """public class EntityBase {
    static void F() {
        TAG_RACE[]    order   =   new   TAG_RACE[2]   {
            TAG_RACE.UNDEAD,
            TAG_RACE.BEAST
        };
    }
}
"""
    assert _extract(tmp_path, tracker, entity, _build_tag_race()) == {11: 0, 20: 1}

    entity_one_line = "class E { void F() { TAG_RACE[] o = new TAG_RACE[3] { TAG_RACE.DEMON, TAG_RACE.MURLOC, TAG_RACE.PIRATE }; } }"
    assert _extract(tmp_path, tracker, entity_one_line, _build_tag_race()) == {15: 0, 14: 1, 23: 2}

    entity_tabs = "class E {\n\tvoid F() {\n\t\tTAG_RACE[]\torder\t=\tnew\tTAG_RACE[1]\t{\tTAG_RACE.DRAGON\t};\n\t}\n}"
    assert _extract(tmp_path, tracker, entity_tabs, _build_tag_race()) == {24: 0}


# --- step_write（spec 步骤 4：DDL + INSERT，sort_order 缺省 -1；步骤 6 验证） ---


def test_write_defaults_missing_sort_order_to_minus_one(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (2,)  # COUNT(*) 验证
    records = [{"m_ID": 11, "m_isRaceTagId": 185}, {"m_ID": 24, "m_isRaceTagId": 186}]

    with patch("src.pipeline.card_race.main.execute_values") as mock_ev:
        step_write(conn, records, {11: 0}, tracker)

    rows = mock_ev.call_args[0][2]
    assert rows == [(11, 185, 0), (24, 186, -1)]  # 未抽取到的 race 降级 -1
    ddl = [c[0][0] for c in _cursor(conn).execute.call_args_list][0]
    assert "CREATE TABLE" in ddl
    conn.commit.assert_called_once()


def test_write_fatal_when_table_empty_after_write(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (0,)
    with patch("src.pipeline.card_race.main.execute_values"):
        with pytest.raises(SystemExit):
            step_write(conn, [{"m_ID": 11, "m_isRaceTagId": 185}], {11: 0}, tracker)


def test_write_rolls_back_and_reraises_on_db_error(tracker):
    conn = _conn()
    with patch("src.pipeline.card_race.main.execute_values", side_effect=Exception("db error")):
        with pytest.raises(Exception, match="db error"):
            step_write(conn, [{"m_ID": 11, "m_isRaceTagId": 185}], {}, tracker)
    conn.rollback.assert_called_once()


# --- step_write_meta（spec 步骤 5） ---


def test_write_meta_upserts_pipeline_meta(tracker):
    conn = _conn()
    step_write_meta(conn, "v1", "abc", tracker)
    upserted = [c[0][1][:3] for c in _cursor(conn).execute.call_args_list]
    assert ("card_race", "v1", "abc") in upserted
    assert ("bacon_subset_race", "v1", "abc") in upserted
    assert all("INSERT INTO pipeline_meta" in c[0][0] for c in _cursor(conn).execute.call_args_list)
    conn.commit.assert_called()
