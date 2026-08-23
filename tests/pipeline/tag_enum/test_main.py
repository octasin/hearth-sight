"""意图源: docs/specs/pipeline/tag_enum/spec.md（降级链关键约束：fallback 永远落 enum_name 不落 GLOBAL_KEY；fatal/error 场景表）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.enum_extractor import enum_extractor
from src.infra.game_strings import game_strings
from src.infra.locale_text import LOCALES
from src.infra.strings import strings
from src.pipeline.tag_enum.main import (
    _build_label_tuple,
    step_get_version,
    step_check_version,
    step_discover_maps,
    step_extract_enums,
    step_load_game_strings,
    step_load_global_txts,
    step_write,
    step_write_meta,
)


def _conn():
    return MagicMock()


def _cursor(conn):
    return conn.cursor.return_value.__enter__.return_value


def make_global_txts(**overrides):
    base = {loc: {} for loc in LOCALES}
    for loc, entries in overrides.items():
        base[loc] = dict(entries)
    return base


# --- _build_label_tuple：spec 降级链 ---


def test_label_tuple_all_locales_translated():
    key = "GLOBAL_KEY"
    global_txts = make_global_txts(**{loc: {key: f"TEXT_{loc}"} for loc in LOCALES})
    missed: dict[str, set[str]] = {}

    result = _build_label_tuple(global_txts, key, "FallbackName", missed)

    assert result == tuple(f"TEXT_{loc}" for loc in LOCALES)
    assert missed == {}


def test_label_tuple_partial_missing_falls_back_to_enum_name():
    key = "PARTIAL_KEY"
    global_txts = make_global_txts(enUS={key: "English"}, zhCN={key: "中文"}, deDE={key: "Deutsch"})
    missed: dict[str, set[str]] = {}

    result = _build_label_tuple(global_txts, key, "MyEnum", missed)

    for i, loc in enumerate(LOCALES):
        if loc in ("enUS", "zhCN", "deDE"):
            assert result[i] == global_txts[loc][key]
        else:
            assert result[i] == "MyEnum"
    assert missed[key] == set(LOCALES) - {"enUS", "zhCN", "deDE"}


def test_label_tuple_key_absent_everywhere():
    global_txts = make_global_txts()
    missed: dict[str, set[str]] = {}

    result = _build_label_tuple(global_txts, "NONEXISTENT_KEY", "MyEnum", missed)

    assert result == ("MyEnum",) * 14
    assert len(missed["NONEXISTENT_KEY"]) == 14


def test_label_tuple_no_global_key_falls_back():
    """GLOBAL_KEY 不存在（None/空）→ 全部 enum_name，且不计入 missed（spec 降级链第三行）。"""
    global_txts = make_global_txts()
    missed: dict[str, set[str]] = {}

    assert _build_label_tuple(global_txts, None, "MyEnum", missed) == ("MyEnum",) * 14
    assert _build_label_tuple(global_txts, "", "EnumName", missed) == ("EnumName",) * 14
    assert missed == {}


def test_label_tuple_missed_accumulates():
    global_txts = make_global_txts(enUS={"KEY_A": "A", "KEY_B": "B"})
    missed: dict[str, set[str]] = {}

    _build_label_tuple(global_txts, "KEY_A", "EnumA", missed)
    _build_label_tuple(global_txts, "KEY_B", "EnumB", missed)

    assert missed["KEY_A"] == missed["KEY_B"] == set(LOCALES) - {"enUS"}


def test_label_tuple_all_empty_locale_dicts():
    global_txts = {loc: {} for loc in LOCALES}
    missed: dict[str, set[str]] = {}

    result = _build_label_tuple(global_txts, "ANY_KEY", "MyEnum", missed)

    assert result == ("MyEnum",) * 14
    assert len(missed["ANY_KEY"]) == 14


def test_label_tuple_translation_overrides_enum_name():
    global_txts = {loc: {"EDGY": "Override"} for loc in LOCALES}
    missed: dict[str, set[str]] = {}

    result = _build_label_tuple(global_txts, "EDGY", "UnusedFallback", missed)

    assert result == ("Override",) * 14
    assert missed == {}


# --- step_check_version（spec 步骤 2） ---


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


# --- step_discover_maps（spec 步骤 3：失败 → fatal） ---


def test_discover_maps_fatal_on_error(tracker):
    err = game_strings._err("GameStrings.cs not found")
    with patch.object(game_strings, "discover_maps", return_value=err):
        with pytest.raises(SystemExit):
            step_discover_maps(tracker)


# --- step_extract_enums（spec 步骤 4：单败跳过 / 全败 fatal） ---


def test_extract_enums_skips_failed_class(tracker):
    maps = {"cards": "CardType", "zones": "Zone"}

    def fake_extract(ec):
        if ec == "Zone":
            return enum_extractor._err("type not found")
        return {1: "ONE", 2: "TWO"}

    with patch.object(enum_extractor, "extract", side_effect=fake_extract):
        result = step_extract_enums(tracker, maps)

    assert result == {"CardType": {1: "ONE", 2: "TWO"}}
    assert tracker.error_count == 1


def test_extract_enums_fatal_when_all_fail(tracker):
    maps = {"cards": "CardType"}
    with patch.object(enum_extractor, "extract", return_value=enum_extractor._err("boom")):
        with pytest.raises(SystemExit):
            step_extract_enums(tracker, maps)


# --- step_load_game_strings（spec 步骤 5：单 variant 失败 → error + 跳过） ---


def test_load_game_strings_skips_failed_variant(tracker):
    maps = {"cards": "CardType", "zones": "Zone"}

    def fake_load_map(variant):
        if variant == "zones":
            return game_strings._err("parse error")
        return {"HERO": "GLOBAL_CARDTYPE_HERO"}

    with patch.object(game_strings, "load_map", side_effect=fake_load_map):
        result = step_load_game_strings(tracker, maps)

    assert result == {"cards": {"HERO": "GLOBAL_CARDTYPE_HERO"}}
    assert tracker.error_count == 1


# --- step_load_global_txts（spec 步骤 6：单 locale 失败 → error + 空表） ---


def test_load_global_txts_degrades_failed_locale(tracker):
    def fake_load(loc, name):
        if loc == "thTH":
            return strings._err("missing")
        return {f"k-{loc}": f"v-{loc}"}

    with patch.object(strings, "load", side_effect=fake_load):
        result = step_load_global_txts(tracker)

    assert result["thTH"] == {}
    assert result["enUS"] == {"k-enUS": "v-enUS"}
    assert tracker.error_count == 1


# --- step_write（spec 步骤 7：组装 + 跳过 + 验证） ---


def test_write_assembles_rows_with_skips_and_fallback(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = (2,)  # COUNT(*) 验证
    zh = LOCALES.index("zhCN")
    maps = {"cards": "CardType", "zones": "Zone"}
    enums = {"CardType": {10: "HERO", 7: "WEAPON"}}
    gs_maps = {"cards": {"HERO": "GLOBAL_CARDTYPE_HERO"}}  # WEAPON 无条目；zones 整体缺
    global_txts = make_global_txts(zhCN={"GLOBAL_CARDTYPE_HERO": "英雄"})

    with patch("src.pipeline.tag_enum.main.execute_values") as mock_ev:
        step_write(conn, maps, enums, gs_maps, global_txts, tracker)

    _cursor(conn).execute.assert_any_call("TRUNCATE tag_enum")
    rows = mock_ev.call_args[0][2]
    # zones 的 enum_class 未提取 + gs_maps 缺 → 只剩 cards 两条
    assert [(r[0], r[1], r[2]) for r in rows] == [("CardType", "cards", 7), ("CardType", "cards", 10)]
    hero_label = rows[1][3]
    assert hero_label[zh] == "英雄"
    assert hero_label[0] == "HERO"  # 无翻译 locale → enum_name（不是 GLOBAL_KEY）
    assert rows[0][3] == ("WEAPON",) * 14  # gs_map 无条目 → 全 enum_name
    conn.commit.assert_called_once()


def test_write_fatal_when_no_rows(tracker):
    conn = _conn()
    maps = {"cards": "CardType"}
    with pytest.raises(SystemExit):
        step_write(conn, maps, enums={}, gs_maps={}, global_txts=make_global_txts(), tracker=tracker)


def test_write_rolls_back_and_reraises_on_db_error(tracker):
    conn = _conn()

    with patch("src.pipeline.tag_enum.main.execute_values", side_effect=Exception("db error")):
        with pytest.raises(Exception, match="db error"):
            step_write(conn, {"cards": "CardType"}, {"CardType": {1: "X"}},
                       {"cards": {}}, make_global_txts(), tracker)

    conn.rollback.assert_called_once()


# --- step_write_meta（spec 步骤 8） ---


def test_write_meta_upserts_pipeline_meta(tracker):
    conn = _conn()
    step_write_meta(conn, "v1", "abc", tracker)
    sql, params = _cursor(conn).execute.call_args[0]
    assert "INSERT INTO pipeline_meta" in sql
    assert "ON CONFLICT (table_name) DO UPDATE" in sql
    assert params[:3] == ("tag_enum", "v1", "abc")
    conn.commit.assert_called_once()


def test_label_tuple_empty_translation_falls_back():
    """spec 降级链第二行的"值为空"分支：空字符串翻译视同缺失，落 enum_name 并记 missed。"""
    zh = LOCALES.index("zhCN")
    global_txts = make_global_txts(enUS={"EDGY": ""}, zhCN={"EDGY": "中文"})
    missed: dict[str, set[str]] = {}

    result = _build_label_tuple(global_txts, "EDGY", "MyEnum", missed)

    assert result[zh] == "中文"
    assert result[0] == "MyEnum"
    assert "enUS" in missed["EDGY"]


def test_get_version_returns_latest_row(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = ("36.0.0.245258", "abc")
    assert step_get_version(conn, tracker) == ("36.0.0.245258", "abc")


def test_get_version_fatal_when_table_empty(tracker):
    conn = _conn()
    _cursor(conn).fetchone.return_value = None
    with pytest.raises(SystemExit):
        step_get_version(conn, tracker)
