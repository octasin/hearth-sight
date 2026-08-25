"""意图源: docs/specs/pipeline/card_text/spec.md（四列处理差异表/渲染降级/幂等 force/端口新鲜度 fail-closed 门禁/修复原则）。

已知盲区（战役报告 2026-08-24 登记）：freshness 门禁先于幂等跳步的执行顺序
无防线——run() 的协作对象全 mock，顺序不可见；防重排需集成级测试（真 freshness
+ mock PG），待下次 card_text 变更时顺手补。"""

import logging
from collections import namedtuple
from unittest.mock import MagicMock, patch

import pytest

import src.pipeline.card_text._git as _git_mod
import src.pipeline.card_text.main as ct_main
from src.pipeline.card_text._git import git_clean
from src.pipeline.card_text.freshness import count_source_files
from src.pipeline.card_text.main import (
    _render_one,
    _write_rows,
    brace_escape,
    card_columns_to_dict,
    step_check_card_asset_data,
    step_check_complete,
    step_get_version_id,
    strip_html_tags,
)
from src.pipeline.card_text.renderer import build_text


# ── 纯工具（spec 四列表的原子操作） ────────────────────────────────────────


def test_strip_html_tags():
    assert strip_html_tags("<b>hello</b> world") == "hello world"
    assert strip_html_tags("<i>text</i>") == "text"
    assert strip_html_tags("plain text") == "plain text"
    assert strip_html_tags("") == ""


def test_brace_escape_named_only():
    assert brace_escape("{某张牌}") == "{{某张牌}}"
    assert brace_escape("{0}/{1}") == "{0}/{1}"  # 数字占位符不转义
    assert brace_escape("{某张牌} costs {0}") == "{{某张牌}} costs {0}"


def test_count_source_files():
    assert count_source_files(" M renderer/builders.py\n M renderer/parser.py\n") == 2
    assert count_source_files("") == 0
    assert count_source_files("  \n") == 0


# ── renderer 冒烟：全部 builder type 不崩（spec 边界：实现不完整按 default_0 渲染） ──


def _make_card(builder_type):
    return {
        "CARD": {
            "m_cardTextBuilderType": builder_type,
            "m_ID": 1,
            "m_textInHand": {"zhCN": "<b>测试</b>：造成$1点伤害。"},
            "m_scriptDataNum1": 3, "m_scriptDataNum2": 5,
            "m_scriptDataNum3": 0, "m_scriptDataNum4": 0,
            "m_scriptDataNum5": 0, "m_scriptDataNum6": 1,
            "m_targetArrowText": {"zhCN": "选择目标"},
            "m_referencedTag": 199, "m_entityDefTags": [199, 205],
        },
        "tags": {48: 3, 199: 4, 202: 4, 205: 3, 212: 3},
        "set_id": 1,
    }


@pytest.mark.parametrize("builder_type", range(0, 101))
def test_builder_type_produces_string(builder_type):
    """空串合法（MODULARENTITY 等无内联文本）。"""
    card = _make_card(builder_type)
    result = build_text(card, "zhCN")
    assert isinstance(result, str)


# ── builder 判例回归 ──────────────────────────────────────────────────────


class TestSixSlots:
    """36.2.2 六槽移植：{0}..{5} 全替换（C# 数组循环泛化）。"""

    def _card(self, text):
        return {
            "CARD": {
                "m_cardTextBuilderType": 31, "m_ID": 1,
                "m_textInHand": {"zhCN": text},
                "m_scriptDataNum1": 1, "m_scriptDataNum2": 2,
                "m_scriptDataNum3": 0, "m_scriptDataNum4": 0,
                "m_scriptDataNum5": 5, "m_scriptDataNum6": 6,
            },
            "tags": {535: 3},
        }

    def test_six_slots_all_replaced(self):
        out = build_text(self._card("招募{0}、{1}、{2}、{3}、{4}和{5}。@"), "zhCN")
        assert out.count("随从类型") == 6
        assert "{" not in out and "}" not in out

    def test_two_slots(self):
        assert build_text(self._card("招募{0}和{1}。"), "zhCN").count("随从类型") == 2

    def test_no_placeholder_passthrough(self):
        assert "随从类型" not in build_text(self._card("造成$1点伤害。"), "zhCN")


class TestUnknownPlaceholderOneLayer:
    """占位符括号恰好一层（用户裁决 2026-08-22；oracle 判例 dbf 105643/105644）。"""

    def _card(self, text, locale="jaJP"):
        return {"CARD": {"m_ID": 1, "m_textInHand": {locale: text},
                         "m_cardTextBuilderType": 18, "m_noteMiniGuid": ""},
                "tags": {}}

    def test_bare_template_gets_brackets(self):
        assert build_text(self._card("召唤{0}。", locale="zhCN"), "zhCN") == "召唤「某张牌」。"

    def test_bracketed_template_no_double(self):
        out = build_text(self._card("「{0}」を使用する。"), "jaJP")
        assert out == "「別のカード」を使用する。"

    def test_bold_wrapped_bracketed_no_double(self):
        out = build_text(self._card("「<b>{0}</b>」を動かす。"), "jaJP")
        assert out == "「<b>別のカード</b>」を動かす。"


class TestMultiAltSegmentClamp:
    """type 28/33 @ 分段越界夹到最近段（C# Mathf.Clamp，2026-08-25 忠实度核对修复）。

    越界域当前数据不触发（955 静态恒 0，全历史 card_tag 无非零行）——钉的是
    未来数据带上越界索引时的行为形状。type 16 越界返全文是另一族 C# 语义
    （HiddenChoiceCardTextBuilder），见同组回归钉。"""

    def _card(self, builder_type, tag_955):
        return {
            "CARD": {
                "m_cardTextBuilderType": builder_type, "m_ID": 1,
                "m_textInHand": {"zhCN": "段零@段一@段二"},
            },
            "tags": {"955": tag_955},
        }

    @pytest.mark.parametrize("builder_type", [28, 33])
    def test_in_range_selects_segment(self, builder_type):
        assert build_text(self._card(builder_type, 2), "zhCN") == "段二"

    @pytest.mark.parametrize("builder_type", [28, 33])
    def test_overflow_clamps_to_last(self, builder_type):
        assert build_text(self._card(builder_type, 5), "zhCN") == "段二"

    @pytest.mark.parametrize("builder_type", [28, 33])
    def test_negative_clamps_to_first(self, builder_type):
        assert build_text(self._card(builder_type, -1), "zhCN") == "段零"

    @pytest.mark.parametrize("builder_type", [28, 33])
    def test_absent_tag_selects_first(self, builder_type):
        card = self._card(builder_type, 0)
        card["tags"] = {}
        assert build_text(card, "zhCN") == "段零"

    def test_hidden_choice_overflow_returns_full_text(self):
        """type 16 越界族回归钉：返全文（非 clamp），防共享 helper 被误统一。"""
        card = {
            "CARD": {
                "m_cardTextBuilderType": 16, "m_ID": 1,
                "m_textInHand": {"zhCN": "甲@乙@丙"},
            },
            "tags": {"2946": 9},
        }
        assert build_text(card, "zhCN") == "甲@乙@丙"


# ── card_columns_to_dict（列 → renderer dict 契约） ────────────────────────


LocaleText = namedtuple("LocaleText", [
    "enUS", "deDE", "esES", "esMX", "frFR", "itIT",
    "jaJP", "koKR", "plPL", "ptBR", "ruRU", "thTH", "zhCN", "zhTW",
])


def test_card_columns_to_dict_locale_namedtuple():
    lt = LocaleText(*["Fireball" if loc == "enUS" else "火球术" if loc == "zhCN" else ""
                      for loc in LocaleText._fields])
    result = card_columns_to_dict(1, lt, 4, "GUID_01")
    assert result["m_ID"] == 1
    assert result["m_textInHand"]["zhCN"] == "火球术"
    assert result["m_textInHand"]["enUS"] == "Fireball"
    assert result["m_cardTextBuilderType"] == 4
    assert result["m_noteMiniGuid"] == "GUID_01"


def test_card_columns_to_dict_none_defaults():
    result = card_columns_to_dict(3, None, None, None)
    assert result["m_textInHand"] == {}
    assert result["m_cardTextBuilderType"] == 0  # None → 0
    assert result["m_noteMiniGuid"] == ""


# ── _render_one：四列差异表（spec §5 心脏） ───────────────────────────────


_ZH = LocaleText._fields.index("zhCN")


def _card_data(raw_zh):
    lt_fields = {loc: "" for loc in LocaleText._fields}
    lt_fields["zhCN"] = raw_zh
    return {"CARD": card_columns_to_dict(1, LocaleText(**lt_fields), 0, ""),
            "tags": {}}


def test_render_one_four_column_differential(tracker):
    """raw 原样 / html 归一+剥排版标记 / plain 再去标签删行 / export 转义全保留。"""
    rows = []
    with patch("src.pipeline.card_text.main.build_text",
               return_value="A\nB <b>X</b> [x]C_D{牌}"):
        _render_one(1, 7, _card_data("<b>原始</b>\n原文"), rows, tracker)

    _, dbf_id, tb_type, raw_lt, html_lt, plain_lt, export_lt, _, _ = rows[0]
    zh = _ZH
    assert (dbf_id, tb_type) == (1, 0)
    assert raw_lt[zh] == "<b>原始</b>\n原文"          # raw：不做任何处理
    assert html_lt[zh] == "A B <b>X</b> C D{牌}"       # \n→空格、[x]/_ 剥、标签保留
    assert plain_lt[zh] == "AB X C D{牌}"              # 标签剥除、\n 删除
    assert export_lt[zh] == "A\nB <b>X</b> [x]C_D{{牌}}"  # 换行/标记保留、命名括号转义


def test_render_one_empty_locale_yields_empty_strings(tracker):
    rows = []
    with patch("src.pipeline.card_text.main.build_text") as mock_bt:
        _render_one(1, 7, _card_data(""), rows, tracker)
    mock_bt.assert_not_called()  # 空 raw 不进渲染
    assert rows[0][3] == tuple("" for _ in LocaleText._fields)


def test_render_one_build_failure_falls_back_to_raw_with_error(tracker):
    rows = []
    with patch("src.pipeline.card_text.main.build_text", side_effect=RuntimeError("boom")):
        _render_one(1, 7, _card_data("raw\ntext <b>k</b>"), rows, tracker)
    html_lt = rows[0][4]
    assert html_lt[_ZH] == "raw text <b>k</b>"  # 降级用原文（经同一显示层清理）
    assert tracker.error_count == 1


def test_render_one_text_in_hand_none_records_error(tracker):
    """防御分支：m_textInHand 非 dict 直传才报 error。上游入口归一（card_asset_data
    步骤 8）后 NULL 不复存在，经 card_columns_to_dict 归一的 {} 走静默空行路径。"""
    rows = []
    _render_one(1, 7, {"CARD": {"m_ID": 1, "m_textInHand": None,
                                "m_cardTextBuilderType": 5}}, rows, tracker)
    assert rows[0][2] == 5
    assert rows[0][3] == tuple("" for _ in LocaleText._fields)
    assert tracker.error_count == 1


def test_render_one_normalized_empty_dict_is_silent(tracker):
    rows = []
    _render_one(1, 7, {"CARD": card_columns_to_dict(1, None, 5, "")}, rows, tracker)
    assert rows[0][2] == 5
    assert rows[0][3] == tuple("" for _ in LocaleText._fields)
    assert tracker.error_count == 0  # None → {} 归一后静默空行


def test_render_one_missing_card_records_error(tracker):
    rows = []
    _render_one(1, 7, {"CARD": None}, rows, tracker)
    assert rows[0][2] == 0  # 无 CARD 数据 → tb_type 只能 0
    assert tracker.error_count == 1


# ── step_check_card_asset_data（spec 步骤 3：缺列/缺数据 fatal） ──────────


def _cad_conn(columns, row_count):
    cur = MagicMock()
    cur.fetchall.return_value = [(c,) for c in columns]
    cur.fetchone.return_value = (row_count,)
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    return conn


def test_check_card_asset_data_passes_when_complete(tracker):
    step_check_card_asset_data(
        _cad_conn(["m_textinhand", "m_cardtextbuildertype", "m_noteminiguid"], 100), 7, tracker)


@pytest.mark.parametrize("missing", ["m_textinhand", "m_cardtextbuildertype", "m_noteminiguid"])
def test_check_card_asset_data_fatal_on_missing_column(missing, tracker):
    cols = {"m_textinhand", "m_cardtextbuildertype", "m_noteminiguid"} - {missing}
    with pytest.raises(SystemExit):
        step_check_card_asset_data(_cad_conn(cols, 100), 7, tracker)


def test_check_card_asset_data_fatal_on_no_rows(tracker):
    with pytest.raises(SystemExit):
        step_check_card_asset_data(
            _cad_conn(["m_textinhand", "m_cardtextbuildertype", "m_noteminiguid"], 0), 7, tracker)


# ── step_get_version_id / step_check_complete（spec 步骤 2 / 幂等 force） ──


def test_get_version_id_fatal_on_no_match(tracker):
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value.fetchone.return_value = None
    with pytest.raises(SystemExit):
        step_get_version_id(conn, "36.0.0", "abc", tracker)


def test_check_complete_exits_without_force(tracker):
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (10,)
    with pytest.raises(SystemExit):
        step_check_complete(conn, 7, tracker)
    conn.close.assert_called_once()


def test_check_complete_force_runs_anyway(tracker):
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (10,)
    step_check_complete(conn, 7, tracker, force=True)
    conn.close.assert_not_called()


# ── _write_rows（spec：DELETE + INSERT 同事务 + 分区） ─────────────────────


def test_write_rows_delete_insert_partition_one_transaction(tracker):
    conn = MagicMock()
    row = (7, 1, 0, ("",) * 14, ("",) * 14, ("",) * 14, ("",) * 14, {}, {})

    with patch("src.pipeline.card_text.main.execute_values") as mock_ev:
        _write_rows(conn, 7, [row], tracker)

    sqls = [c[0][0] for c in conn.cursor.return_value.__enter__.return_value.execute.call_args_list]
    assert any("PARTITION OF card_text FOR VALUES IN (7)" in s for s in sqls)
    assert any("DELETE FROM card_text" in s for s in sqls)
    insert_rows = mock_ev.call_args[0][2]
    assert insert_rows == [row[:7]]  # 9 元组裁剪前 7 列入库
    conn.commit.assert_called_once()


def test_write_rows_rolls_back_on_error(tracker):
    conn = MagicMock()
    row = (7, 1, 0, ("",) * 14, ("",) * 14, ("",) * 14, ("",) * 14, {}, {})
    with patch("src.pipeline.card_text.main.execute_values", side_effect=Exception("db error")):
        with pytest.raises(Exception, match="db error"):
            _write_rows(conn, 7, [row], tracker)
    conn.rollback.assert_called_once()


# ── run()：端口新鲜度门禁三分支（spec 步骤 0/4，fail-closed） ─────────────


def _tracker_logger():
    logger = logging.getLogger("pipeline-test")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    logger.propagate = False
    return logger


def _run_with(pending, confirmed):
    """以给定门禁状态跑 run()，返回 (step_render mock, advance_baseline mock, 退出码或 None)。"""
    import contextlib
    patches = (
        patch.object(ct_main, "get_current_version", return_value=("36.0.0", "abc")),
        patch.object(ct_main, "step_connect"),
        patch.object(ct_main, "register_types"),
        patch.object(ct_main, "step_get_version_id", return_value=7),
        patch.object(ct_main, "step_check_card_asset_data"),
        patch.object(ct_main, "refresh_cs"),
        patch.object(ct_main, "write_version_file"),
        patch.object(ct_main, "ensure_baseline"),
        patch.object(ct_main, "pending_changes",
                     return_value=(pending, ["b.py"] if pending else [])),
        patch.object(ct_main, "load_coverage", return_value={}),
        patch.object(ct_main, "coverage_confirmed_for", return_value=confirmed),
        patch.object(ct_main, "advance_baseline"),
        patch.object(ct_main, "write_pending_manifest", return_value="pending_changes.toml"),
        patch.object(ct_main, "step_check_complete"),
        patch.object(ct_main, "step_render"),
        patch.object(ct_main, "setup_logger", return_value=_tracker_logger()),
    )
    with contextlib.ExitStack() as stack:
        entered = [stack.enter_context(p) for p in patches]
        # patches 序：...11=advance_baseline, 14=step_render（复核修正：原 [-6] 误指
        # coverage_confirmed_for，使 advance_baseline 断言空转）
        adv_mock, render_mock = entered[11], entered[14]
        try:
            ct_main.run()
            exit_code = None
        except SystemExit as e:
            exit_code = e.code
    return render_mock, adv_mock, exit_code


def test_run_gate_no_pending_renders(tracker):
    render_mock, adv_mock, exit_info = _run_with(pending=False, confirmed=False)
    render_mock.assert_called_once()
    adv_mock.assert_not_called()


def test_run_gate_confirmed_advances_baseline_and_renders(tracker):
    render_mock, adv_mock, exit_info = _run_with(pending=True, confirmed=True)
    adv_mock.assert_called_once()
    render_mock.assert_called_once()


def test_run_gate_unconfirmed_fail_closed(tracker):
    """欠账未确认 → 写欠账清单 + fatal，绝不渲染（错误文本不得流向 card_image）。"""
    render_mock, adv_mock, exit_info = _run_with(pending=True, confirmed=False)
    render_mock.assert_not_called()
    assert exit_info is not None and exit_info != 0 and exit_info != 2  # fatal 退出码


# ── git_clean（freshness 基线维护工具） ───────────────────────────────────


def _mock_run(returncodes):
    idx = [0]

    def _run(cmd, **kwargs):
        rc = returncodes[min(idx[0], len(returncodes) - 1)]
        idx[0] += 1
        m = MagicMock()
        m.returncode = rc
        m.stdout = ""
        m.stderr = "error" if rc != 0 else ""
        return m

    return _run


def test_git_clean_no_git_dir_skips(tmp_path):
    with patch.object(_git_mod, "CARDTEXT_CS", tmp_path), \
         patch("subprocess.run") as mock_run:
        git_clean(MagicMock())
    mock_run.assert_not_called()


def test_git_clean_not_a_repo_skips(tmp_path):
    (tmp_path / ".git").mkdir()
    with patch.object(_git_mod, "CARDTEXT_CS", tmp_path), \
         patch("subprocess.run", side_effect=_mock_run([1])):
        git_clean(MagicMock())


def test_git_clean_no_head_skips(tmp_path):
    (tmp_path / ".git").mkdir()
    with patch.object(_git_mod, "CARDTEXT_CS", tmp_path), \
         patch("subprocess.run", side_effect=_mock_run([0, 1])):
        git_clean(MagicMock())


def test_git_clean_normal_resets_head(tmp_path):
    (tmp_path / ".git").mkdir()
    commands = []

    def _capture(cmd, **kwargs):
        commands.append(cmd)
        m = MagicMock()
        m.returncode = 0
        m.stdout = m.stderr = ""
        return m

    with patch.object(_git_mod, "CARDTEXT_CS", tmp_path), \
         patch("subprocess.run", side_effect=_capture):
        git_clean(MagicMock())

    assert commands[0] == ["git", "rev-parse", "--git-dir"]
    assert commands[1] == ["git", "rev-parse", "--verify", "HEAD"]
    assert commands[2] == ["git", "reset", "--hard", "HEAD"]


def test_git_clean_reset_failure_logs_error(tmp_path, tracker):
    (tmp_path / ".git").mkdir()
    with patch.object(_git_mod, "CARDTEXT_CS", tmp_path), \
         patch("subprocess.run", side_effect=_mock_run([0, 0, 1])):
        git_clean(tracker)
    assert tracker.error_count == 1
