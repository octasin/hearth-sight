"""意图源: docs/specs/pipeline/tag_registry/spec.md（状态机/骨架合并/7d 类型违背表/acknowledged 过滤/W3② 守卫写入）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.enum_extractor import enum_extractor
import src.pipeline.tag_registry.main as tr_main
from src.pipeline.tag_registry.main import (
    _apply_validation_result,
    _check_reference_integrity,
    _check_type_violations,
    _validate_tags,
    step3_game_tag,
    step5b_tag_inclusion,
    step5c_validation_targets,
    step5e_retirement,
    step6_finalize,
    step7_write,
)


# ── step6_finalize（spec 步骤 8 收尾 status） ─────────────────────────────


def test_finalize_new_when_unknown_and_first_seen_this_version():
    tags = {"999": {"type": "unknown", "first_seen_version": "1.0"}}
    step6_finalize(tags, "1.0", set())
    assert tags["999"]["status"] == "new"


def test_finalize_pending_when_unknown_older_version():
    tags = {"48": {"type": "unknown", "first_seen_version": "0.9"}}
    step6_finalize(tags, "1.0", set())
    assert tags["48"]["status"] == "pending"


def test_finalize_done_when_type_annotated():
    tags = {"48": {"type": "scalar", "first_seen_version": "1.0"}}
    step6_finalize(tags, "1.0", set())
    assert tags["48"]["status"] == "done"


def test_finalize_skips_status_changed_and_retired():
    tags = {
        "1": {"type": "unknown", "first_seen_version": "1.0"},   # 已被改状态
        "2": {"type": "unknown", "status": "retired", "first_seen_version": "0.9"},
        "3": {"type": "scalar", "first_seen_version": "0.9"},
    }
    step6_finalize(tags, "1.0", {"1"})
    assert "status" not in tags["1"]
    assert tags["2"]["status"] == "retired"
    assert tags["3"]["status"] == "done"


def test_finalize_ignored_becomes_done_and_clears_reason():
    tags = {"48": {"type": "ignored", "status": "review",
                   "first_seen_version": "0.9", "review_reason": "旧原因"}}
    step6_finalize(tags, "1.0", set())
    assert tags["48"]["status"] == "done"
    assert "review_reason" not in tags["48"]


# ── step5b_tag_inclusion（spec 7b：退役复现警报） ─────────────────────────


def test_inclusion_reactivates_retired_tag():
    tags = {"48": {"status": "retired"}}
    _, changed = step5b_tag_inclusion(tags, {"48": 100})
    assert tags["48"]["status"] == "review"
    assert tags["48"]["review_reason"] == "已退役 tag 重新出现"
    assert "48" in changed


def test_inclusion_active_and_absent_tags_unaffected():
    tags = {"48": {"status": "done"}, "99": {"status": "retired"}}
    _, changed = step5b_tag_inclusion(tags, {"48": 100})
    assert tags["48"]["status"] == "done"
    assert tags["99"]["status"] == "retired"
    assert "48" not in changed


# ── step5c_validation_targets（spec 7c：人工变更检测） ────────────────────


def test_targets_new_pending_annotated_included():
    tags = {
        "1": {"status": "new", "type": "scalar"},
        "2": {"status": "pending", "type": "enum"},
    }
    targets, _ = step5c_validation_targets(tags)
    assert targets == {"1", "2"}


def test_targets_done_review_annotated_included():
    """7c 入口分支：done/review + 人工已标注 type → 纳入值校验（复核补——删除
    main 的 else 分支此测试必须红）。"""
    tags = {"1": {"status": "done", "type": "scalar"},
            "2": {"status": "review", "type": "enum", "enum_ref": "x"}}
    targets, _ = step5c_validation_targets(tags)
    assert targets == {"1", "2"}


def test_targets_unknown_skipped():
    tags = {
        "1": {"status": "new", "type": "unknown"},
        "2": {"status": "pending", "type": "unknown"},
        "3": {"status": "retired", "type": "scalar"},
    }
    targets, _ = step5c_validation_targets(tags)
    assert targets == set()


def test_targets_done_review_unknown_demoted_to_pending():
    tags = {
        "1": {"status": "done", "type": "unknown", "review_reason": "x"},
        "2": {"status": "review", "type": "unknown"},
    }
    targets, changed = step5c_validation_targets(tags)
    assert targets == set()
    assert tags["1"]["status"] == "pending" and "review_reason" not in tags["1"]
    assert tags["2"]["status"] == "pending"
    assert changed == {"1", "2"}


def test_targets_ignored_skipped_and_untouched():
    tags = {"1": {"status": "review", "type": "ignored", "review_reason": "旧问题"}}
    targets, changed = step5c_validation_targets(tags)
    assert targets == set() and changed == set()
    assert tags["1"]["status"] == "review" and "review_reason" in tags["1"]


# ── step5e_retirement（spec 7e：全源消失 → retired） ──────────────────────


def test_retirement_unseen_tag_retired_with_zero_count():
    tags = {"48": {"status": "done", "card_count": 100, "review_reason": "x"}}
    changed = step5e_retirement(tags, set(), set())
    assert tags["48"]["status"] == "retired"
    assert tags["48"]["card_count"] == 0
    assert "review_reason" not in tags["48"]
    assert "48" in changed


def test_retirement_kept_by_any_source():
    tags = {
        "1": {"status": "done"}, "2": {"status": "done"}, "3": {"status": "done"},
    }
    step5e_retirement(tags, {"1"}, {"3"})
    assert tags["1"]["status"] == "done"
    assert tags["3"]["status"] == "done"
    assert tags["2"]["status"] == "retired"


# ── _check_reference_integrity（spec 7d 引用完整性） ──────────────────────


def test_ref_integrity_enum_and_bitfield_missing_refs():
    assert _check_reference_integrity("enum", {"type": "enum"}) == ["enum_ref 未设置"]
    assert _check_reference_integrity("enum", {"type": "enum", "enum_ref": ""}) == ["enum_ref 未设置"]
    assert _check_reference_integrity("bitfield", {"type": "bitfield"}) == ["bit_enum 未设置"]
    assert _check_reference_integrity("bitfield", {"type": "bitfield", "bit_enum": ""}) == ["bit_enum 未设置"]


def test_ref_integrity_refs_set_or_other_types_pass():
    assert _check_reference_integrity("enum", {"enum_ref": "s_classNames"}) == []
    assert _check_reference_integrity("bitfield", {"bit_enum": "s_spellSchoolNames"}) == []
    for t in ("scalar", "bool", "unknown"):
        assert _check_reference_integrity(t, {}) == []


# ── _check_type_violations（spec 7d 类型违背表） ──────────────────────────


def _with_known(known):
    return patch.object(tr_main, "_get_known_values", return_value=known)


def test_violations_enum_new_value(tracker):
    tag = {"type": "enum", "enum_ref": "s_classNames"}
    with _with_known({1, 2}):
        reasons = _check_type_violations("enum", tag, [1, 2, 99], MagicMock(), {})
    assert reasons == ["新枚举值: [99]"]


def test_violations_enum_all_known_passes(tracker):
    with _with_known({1, 2}):
        assert _check_type_violations("enum", {"enum_ref": "x"}, [1, 2], MagicMock(), {}) == []


def test_violations_enum_unresolvable_ref(tracker):
    with _with_known(None):
        reasons = _check_type_violations("enum", {"enum_ref": "nope"}, [1], MagicMock(), {})
    assert reasons == ["enum_ref 无法解析（tag_enum 中无对应 variant）"]


def test_violations_bitfield_new_bit(tracker):
    # 值 3 = bit0|bit1；已知仅 bit0 → 新 bit 位 [2]
    with _with_known({1}):
        reasons = _check_type_violations("bitfield", {"bit_enum": "x"}, [3], MagicMock(), {})
    assert reasons == ["新 bit 位: [2]"]


def test_violations_bitfield_all_known_and_zero_ignored(tracker):
    with _with_known({1, 2}):
        assert _check_type_violations("bitfield", {"bit_enum": "x"}, [3, 0], MagicMock(), {}) == []


def test_violations_bool_undecided_multi_values(tracker):
    tag = {"type": "bool", "bool_kind": "undecided"}
    assert _check_type_violations("bool", tag, [0, 1], MagicMock(), {}) == \
        ["bool_kind 未决定，存在 >=2 的值: [0, 1]"]


def test_violations_bool_decided_or_single_pass():
    assert _check_type_violations("bool", {"bool_kind": "eq1"}, [0, 1], MagicMock(), {}) == []
    assert _check_type_violations("bool", {"bool_kind": "undecided"}, [1], MagicMock(), {}) == []


# ── _apply_validation_result（spec 7d 收尾：全部通过/有违背） ─────────────


def test_apply_result_with_reasons_review_joined():
    tag = {"type": "enum", "status": "done"}
    _apply_validation_result(tag, ["enum_ref 未设置", "新枚举值: [99]"])
    assert tag["status"] == "review"
    assert tag["review_reason"] == "enum_ref 未设置; 新枚举值: [99]"


def test_apply_result_no_reasons_by_type():
    tag = {"type": "scalar", "status": "review", "review_reason": "旧"}
    _apply_validation_result(tag, [])
    assert tag["status"] == "done" and "review_reason" not in tag

    tag = {"type": "unknown", "status": "new"}
    _apply_validation_result(tag, [])
    assert tag["status"] == "pending"

    tag = {}  # 缺 type → unknown
    _apply_validation_result(tag, [])
    assert tag["status"] == "pending"

    tag = {"type": "ignored", "status": "new"}
    _apply_validation_result(tag, [])
    assert tag["status"] == "done"


# ── _validate_tags：acknowledged 过滤（spec 7d） ─────────────────────────


def test_validate_tags_filters_acknowledged_cards(tracker):
    tags = {48: {"type": "enum", "enum_ref": "x", "status": "done",
                 "acknowledged": ["dbf_bad"]}}
    values = {48: [(1, "dbf_ok"), (2, "dbf_ok2"), (99, "dbf_bad")]}

    with patch.object(tr_main, "_fetch_tag_values", return_value=values), \
         patch.object(tr_main, "_get_known_values", return_value={1}):
        _validate_tags(tracker, MagicMock(), 7, tags, {}, [48])

    # 99 来自 acknowledged 卡，不进 distinct → 违背只报 [2]
    assert tags[48]["status"] == "review"
    assert tags[48]["review_reason"] == "新枚举值: [2]"


def test_validate_tags_no_tags_noop(tracker):
    _validate_tags(tracker, MagicMock(), 7, {}, {}, [])
    # 无目标即无查询——不崩即可


# ── step3_game_tag（spec 步骤 3：骨架 + 重命名追踪 + 退役复现） ───────────


def test_step3_new_tag_skeleton(tracker):
    with patch.object(enum_extractor, "extract",
                      return_value={48: "HEALTH", 199: "TAG_LAST_KNOWN_COST_IN_HAND"}):
        tags, seen, changed = step3_game_tag(tracker, {}, "1.0")
    assert seen == {48, 199}
    assert changed == {48, 199}
    for tid in (48, 199):  # 管线键型为 int（step2 以 int(key) 归一）
        assert tags[tid]["type"] == "unknown"
        assert tags[tid]["status"] == "new"
        assert tags[tid]["first_seen_version"] == "1.0"
        assert tags[tid]["aliases"] == []


def test_step3_existing_tag_rename_preserves_manual_fields(tracker):
    old = {48: {"name": "生命值", "type": "scalar", "status": "done",
                "first_seen_version": "0.9", "aliases": ["hp"],
                "game_tag_name": "OLD_NAME"}}
    with patch.object(enum_extractor, "extract", return_value={48: "HEALTH"}):
        tags, _, changed = step3_game_tag(tracker, old, "1.0")
    assert tags[48]["game_tag_name"] == "HEALTH"  # 追踪重命名
    assert tags[48]["name"] == "生命值"            # 人工字段原样
    assert tags[48]["aliases"] == ["hp"]
    assert tags[48]["first_seen_version"] == "0.9"
    assert tags[48]["status"] == "done"
    assert 48 not in changed


def test_step3_retired_reappears_as_review(tracker):
    old = {48: {"status": "retired", "type": "scalar", "first_seen_version": "0.9"}}
    with patch.object(enum_extractor, "extract", return_value={48: "HEALTH"}):
        tags, seen, changed = step3_game_tag(tracker, old, "1.0")
    assert tags[48]["status"] == "review"
    assert tags[48]["review_reason"] == "已退役 tag 重新出现"
    assert 48 in changed


def test_step3_extract_error_fatal(tracker):
    with patch.object(enum_extractor, "extract",
                      return_value=enum_extractor._err("ilspycmd crashed")):
        with pytest.raises(SystemExit):
            step3_game_tag(tracker, {}, "1.0")


# ── step7_write（spec 步骤 9：守卫写入） ──────────────────────────────────


def _patch_store(path):
    return patch.object(tr_main, "STORE_PATH", str(path))


def test_write_guard_fatal_leaves_live_file_untouched(tmp_path, tracker):
    store = tmp_path / "tag_registry.toml"
    baseline = """\
[tags.48]
type = "scalar"
name = "生命值"
status = "done"
first_seen_version = "0.9"
"""
    store.write_text(baseline, encoding="utf-8")
    # 新写入完全丢失 48（name 非空人工字段）→ 守卫 fatal
    with _patch_store(store):
        with pytest.raises(SystemExit):
            step7_write(tracker, {"199": {"type": "unknown", "status": "new",
                                          "first_seen_version": "1.0"}},
                        {}, "1.0", "abc")
    assert store.read_text(encoding="utf-8") == baseline
    assert not store.with_suffix(".tmp").exists()


def test_write_round_trip_preserves_manual_fields(tmp_path, tracker):
    store = tmp_path / "tag_registry.toml"
    tags = {"48": {"type": "scalar", "name": "生命值", "aliases": ["hp"],
                   "status": "done", "first_seen_version": "0.9", "card_count": 3}}
    with _patch_store(store):
        step7_write(tracker, tags, {"s_classNames": "TAG_CLASS"}, "1.0", "abc")
    import tomllib
    parsed = tomllib.loads(store.read_text(encoding="utf-8"))
    entry = parsed["tags"]["48"]
    assert entry["name"] == "生命值"
    assert entry["aliases"] == ["hp"]
    assert parsed["metadata"]["version"] == "1.0"
    assert parsed["metadata"]["s_classNames"] == "TAG_CLASS"
