"""Tests for card_text pipeline — text utilities + renderer smoke test."""

import pytest

from unittest.mock import MagicMock, patch

from collections import namedtuple

import logging

from src.infra.logging import ErrorTracker
from src.pipeline.card_text.main import (
    card_columns_to_dict,
    step_check_card_asset_data,
    strip_html_tags,
    brace_escape,
)
from src.pipeline.card_text.freshness import count_source_files
from src.pipeline.card_text._git import git_clean
import src.pipeline.card_text._git as _git_mod
from src.pipeline.card_text.renderer import build_text


class TestStripHtmlTags:
    def test_removes_bold_tags(self):
        assert strip_html_tags("<b>hello</b> world") == "hello world"

    def test_removes_italic_tags(self):
        assert strip_html_tags("<i>text</i>") == "text"

    def test_no_tags_passes_through(self):
        assert strip_html_tags("plain text") == "plain text"

    def test_empty_string(self):
        assert strip_html_tags("") == ""


class TestBraceEscape:
    def test_escapes_named_braces(self):
        assert brace_escape("{某张牌}") == "{{某张牌}}"

    def test_leaves_numeric_braces_unchanged(self):
        assert brace_escape("{0}/{1}") == "{0}/{1}"

    def test_mixed_braces(self):
        result = brace_escape("{某张牌} costs {0}")
        assert result == "{{某张牌}} costs {0}"


class TestCountSourceFiles:
    def test_counts_all_files_in_stat(self):
        stat = """
 M renderer/builders.py
 M renderer/parser.py
"""
        assert count_source_files(stat) == 2

    def test_empty_stat_returns_zero(self):
        assert count_source_files("") == 0
        assert count_source_files("  \n") == 0


# ── renderer smoke: every builder type produces a string ────────────

def _make_card(builder_type):
    return {
        "CARD": {
            "m_cardTextBuilderType": builder_type,
            "m_ID": 1,
            "m_textInHand": {"zhCN": "<b>测试</b>：造成$1点伤害。"},
            "m_scriptDataNum1": 3,
            "m_scriptDataNum2": 5,
            "m_scriptDataNum3": 0,
            "m_scriptDataNum4": 0,
            "m_scriptDataNum5": 0,
            "m_scriptDataNum6": 1,
            "m_targetArrowText": {"zhCN": "选择目标"},
            "m_referencedTag": 199,
            "m_entityDefTags": [199, 205],
        },
        "tags": {48: 3, 199: 4, 202: 4, 205: 3, 212: 3},
        "set_id": 1,
    }


@pytest.mark.parametrize("builder_type", range(0, 101))
def test_builder_type_produces_string(builder_type):
    """All builder types 0–100: render must not crash.
    Empty string is valid (MODULAR_ENTITY etc. have no inline card text)."""
    card = _make_card(builder_type)
    result = build_text(card, "zhCN")
    assert isinstance(result, str), f"builder {builder_type}: expected str, got {type(result).__name__}"


# ── git_clean ────────────────────────────────────────────────────────────

class _Fatal(Exception):
    pass


@pytest.fixture
def git_tracker():
    import logging
    from src.infra.logging import ErrorTracker
    t = ErrorTracker(logging.getLogger("test"))
    t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
    return t


def _mock_run(returncodes=None):
    """subprocess.run mock that returns successive returncodes."""
    if returncodes is None:
        returncodes = [0, 0, 0, 0]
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


class TestGitClean:
    def test_no_git_dir_skips(self, tmp_path):
        with patch.object(_git_mod, "CARDTEXT_CS", tmp_path):
            with patch("subprocess.run") as mock_run:
                git_clean(MagicMock())
        mock_run.assert_not_called()

    def test_not_a_repo_skips(self, tmp_path):
        (tmp_path / ".git").mkdir()
        with patch.object(_git_mod, "CARDTEXT_CS", tmp_path):
            with patch("subprocess.run", side_effect=_mock_run([1])):
                git_clean(MagicMock())

    def test_no_head_skips(self, tmp_path):
        (tmp_path / ".git").mkdir()
        with patch.object(_git_mod, "CARDTEXT_CS", tmp_path):
            with patch("subprocess.run", side_effect=_mock_run([0, 1])):
                git_clean(MagicMock())

    def test_normal_resets_head(self, tmp_path):
        (tmp_path / ".git").mkdir()
        commands_called = []
        def _capture(cmd, **kwargs):
            commands_called.append(cmd)
            m = MagicMock(); m.returncode = 0; m.stdout = ""; m.stderr = ""
            return m

        with patch.object(_git_mod, "CARDTEXT_CS", tmp_path):
            with patch("subprocess.run", side_effect=_capture):
                git_clean(MagicMock())

        assert commands_called[0] == ["git", "rev-parse", "--git-dir"]
        assert commands_called[1] == ["git", "rev-parse", "--verify", "HEAD"]
        assert commands_called[2] == ["git", "reset", "--hard", "HEAD"]

    def test_reset_failure_logs_error(self, tmp_path):
        (tmp_path / ".git").mkdir()
        tracker = MagicMock()
        with patch.object(_git_mod, "CARDTEXT_CS", tmp_path):
            with patch("subprocess.run", side_effect=_mock_run([0, 0, 1])):
                git_clean(tracker)
        tracker.error.assert_called_once()


# ── card_columns_to_dict ──────────────────────────────────────────────


# Simulated psycopg2 locale_text namedtuple (same structure as register_composite output)
LocaleText = namedtuple("LocaleText", [
    "enUS", "deDE", "esES", "esMX", "frFR", "itIT",
    "jaJP", "koKR", "plPL", "ptBR", "ruRU", "thTH", "zhCN", "zhTW",
])


class TestCardColumnsToDict:
    def test_locale_text_to_dict(self):
        lt = LocaleText(
            "Fireball", "Feuerball", "Bola", "Bola", "Boule", "Palla",
            "ファイア", "화염구", "Kula", "Bola", "Огненный", "ลูกไฟ", "火球术", "火球術",
        )
        result = card_columns_to_dict(1, lt, 0, "GUID_01")
        assert result["m_ID"] == 1
        assert result["m_textInHand"]["zhCN"] == "火球术"
        assert result["m_textInHand"]["enUS"] == "Fireball"
        assert result["m_cardTextBuilderType"] == 0
        assert result["m_noteMiniGuid"] == "GUID_01"

    def test_none_locale_becomes_empty_dict(self):
        result = card_columns_to_dict(2, None, 4, "")
        assert result["m_textInHand"] == {}

    def test_none_builder_type_defaults_zero(self):
        result = card_columns_to_dict(3, None, None, None)
        assert result["m_cardTextBuilderType"] == 0

    def test_empty_guid_becomes_empty_string(self):
        result = card_columns_to_dict(4, None, 0, "")
        assert result["m_noteMiniGuid"] == ""


# ── step_check_card_asset_data ────────────────────────────────────────


class _Fatal(Exception):
    pass


class TestCheckCardAssetData:
    @staticmethod
    def _mock_conn(columns, row_count):
        cur = MagicMock()
        cur.fetchall.return_value = [(c,) for c in columns]
        cur.fetchone.return_value = (row_count,)
        cur.__enter__.return_value = cur
        conn = MagicMock()
        conn.cursor.return_value = cur
        return conn

    @staticmethod
    def _tracker():
        t = ErrorTracker(logging.getLogger("test"))
        t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
        return t

    def test_pass_when_all_columns_exist_and_have_data(self):
        conn = self._mock_conn(
            ["m_textinhand", "m_cardtextbuildertype", "m_noteminiguid"], 100)
        step_check_card_asset_data(conn, 1, self._tracker())

    def test_fatal_when_m_textinhand_missing(self):
        conn = self._mock_conn(["m_cardtextbuildertype", "m_noteminiguid"], 100)
        with pytest.raises(_Fatal):
            step_check_card_asset_data(conn, 1, self._tracker())

    def test_fatal_when_m_cardtextbuildertype_missing(self):
        conn = self._mock_conn(["m_textinhand", "m_noteminiguid"], 100)
        with pytest.raises(_Fatal):
            step_check_card_asset_data(conn, 1, self._tracker())

    def test_fatal_when_m_noteminiguid_missing(self):
        conn = self._mock_conn(["m_textinhand", "m_cardtextbuildertype"], 100)
        with pytest.raises(_Fatal):
            step_check_card_asset_data(conn, 1, self._tracker())

    def test_fatal_when_no_rows_for_version(self):
        conn = self._mock_conn(
            ["m_textinhand", "m_cardtextbuildertype", "m_noteminiguid"], 0)
        with pytest.raises(_Fatal):
            step_check_card_asset_data(conn, 1, self._tracker())


class TestReferenceSdnCardRaceSixSlots:
    """36.2.2 六槽移植：{0}..{5} 全部占位符替换（C# 数组循环泛化）。"""

    def _card(self, text):
        return {
            "CARD": {
                "m_cardTextBuilderType": 31,
                "m_ID": 1,
                "m_textInHand": {"zhCN": text},
                "m_scriptDataNum1": 1, "m_scriptDataNum2": 2,
                "m_scriptDataNum3": 0, "m_scriptDataNum4": 0,
                "m_scriptDataNum5": 5, "m_scriptDataNum6": 6,
            },
            "tags": {535: 3},
        }

    def test_six_slots_all_replaced(self):
        card = self._card("招募{0}、{1}、{2}、{3}、{4}和{5}。@")
        out = build_text(card, "zhCN")
        assert out.count("随从类型") == 6
        assert "{" not in out and "}" not in out

    def test_two_slot_text_unchanged_behavior(self):
        card = self._card("招募{0}和{1}。")
        out = build_text(card, "zhCN")
        assert out.count("随从类型") == 2

    def test_no_placeholder_passthrough(self):
        card = self._card("造成$1点伤害。")
        out = build_text(card, "zhCN")
        assert "随从类型" not in out


class TestUnknownPlaceholderOneLayer:
    """占位符括号恰好一层（用户裁决 2026-08-22：模板自带「」不重复）。

    游戏三 locale 实测 GAMEPLAY_UNKNOWN_CREATED_BY 均为裸值（某张牌/another card/
    別のカード），「」由 _fill_unknown 统一加——jaJP 模板常自带「{0}」（含夹
    <b> 标签变体），双层括号即 bug（oracle diff 判例 dbf 105643/105644）。
    """

    def _card(self, text, builder_type=18, locale="jaJP"):
        return {"CARD": {"m_ID": 1, "m_textInHand": {locale: text},
                         "m_cardTextBuilderType": builder_type, "m_noteMiniGuid": ""},
                "tags": {}}

    def test_bare_template_gets_brackets(self):
        out = build_text(self._card("召唤{0}。", locale="zhCN"), "zhCN")
        assert out == "召唤「某张牌」。"

    def test_bracketed_template_no_double(self):
        out = build_text(self._card("「{0}」を使用する。"), "jaJP")
        assert out == "「別のカード」を使用する。"
        assert "「「" not in out

    def test_bold_wrapped_bracketed_template_no_double(self):
        out = build_text(self._card("「<b>{0}</b>」を動かす。"), "jaJP")
        assert out == "「<b>別のカード</b>」を動かす。"
        assert "「「" not in out
