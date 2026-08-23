"""意图源: docs/specs/pipeline/tag_code_refs/spec.md（Pass1 状态机检测规则表/Pass2 清洗与 scope 索引/2f 合并写入）。"""

import tomllib
from unittest.mock import MagicMock, patch

import pytest

from src.infra.enum_extractor import enum_extractor
import src.pipeline.tag_code_refs.main as cr_main
from src.pipeline.tag_code_refs.main import (
    _Range,
    _Scope,
    _build_scopes,
    _clean_braces,
    _clean_hits,
    _extract,
    _extract_method_name,
    _find_scope,
    _inside_any,
    _scan_strings_and_comments,
)


def _rt(ranges):
    return [(r.start, r.end) for r in ranges]


# ── _extract_method_name（spec 2f title 格式的方法名提取） ────────────────


def test_extract_method_name_variants():
    assert _extract_method_name("void Foo()") == "Foo"
    assert _extract_method_name("private async Task<int> DoSomething(") == "DoSomething"
    assert _extract_method_name("List<T> GetList()") == "GetList"
    assert _extract_method_name("prefix_Method_Name123()") == "prefix_Method_Name123"
    assert _extract_method_name("void Foo(int x = Math.Max(1, 2))") == "Foo"  # 首个 '(' 前


def test_extract_method_name_no_match_variants():
    assert _extract_method_name("no parens here") is None
    assert _extract_method_name("") is None
    assert _extract_method_name("()") is None
    # 已知局限：无参泛型 Foo<T>() 的 '(' 前是 '>' 非 \w+，regex 不匹配
    assert _extract_method_name("void Foo<T>()") is None


# ── _scan_strings_and_comments（spec Pass 1 检测规则表） ──────────────────


def test_scan_plain_and_escaped_string():
    assert _rt(_scan_strings_and_comments('"hello"')[0]) == [(0, 7)]
    assert _rt(_scan_strings_and_comments(r'"he\"llo"')[0]) == [(0, 9)]  # 转义引号不终止
    assert _rt(_scan_strings_and_comments('""')[0]) == [(0, 2)]


def test_scan_unclosed_string_does_not_crash():
    strings, _ = _scan_strings_and_comments('"unclosed')
    assert len(strings) == 1 and strings[0].start == 0


def test_scan_line_comment():
    text = "int x = 1; // comment\nint y = 2;"
    strings, comments = _scan_strings_and_comments(text)
    assert strings == []
    assert _rt(comments) == [(11, 21)]
    # 无换行 → end 指文本末尾
    _, comments = _scan_strings_and_comments("// comment only")
    assert comments[0].start == 0 and comments[0].end == len("// comment only")


def test_scan_block_comment():
    assert _rt(_scan_strings_and_comments("/* multi\nline */")[1]) == [(0, 16)]
    assert _rt(_scan_strings_and_comments("/* simple */")[1]) == [(0, 12)]


def test_scan_verbatim_string():
    assert _rt(_scan_strings_and_comments('@"hello"')[0]) == [(0, 8)]
    assert _rt(_scan_strings_and_comments('@"he""llo"')[0]) == [(0, 10)]  # "" 转义


def test_scan_interpolated_string_segments():
    # 无代码洞：单段
    assert _rt(_scan_strings_and_comments('$"hello"')[0]) == [(2, 7)]
    # 有代码洞：拆两段，{x} 洞留给 Pass 2（真实代码不过滤）
    strings, _ = _scan_strings_and_comments('$"value: {x} end"')
    assert len(strings) == 2
    assert strings[0].start > 1 and strings[1].start > strings[0].end
    # 仅代码洞 → 零段
    assert _scan_strings_and_comments('$"{x}"')[0] == []


def test_scan_char_literals():
    assert _rt(_scan_strings_and_comments("'c'")[0]) == [(0, 3)]
    assert _rt(_scan_strings_and_comments(r"'\''")[0]) == [(0, 4)]


def test_scan_no_cross_contamination():
    # 字符串内注释标记 / 注释内引号，均不误判
    assert _scan_strings_and_comments('"/* not a comment */"')[1] == []
    assert len(_scan_strings_and_comments('"/* not a comment */"')[0]) == 1
    assert _scan_strings_and_comments('// "not a string"')[0] == []
    assert len(_scan_strings_and_comments('// "not a string"')[1]) == 1
    text = '/* "not" ' + "'a' */"
    assert _scan_strings_and_comments(text)[0] == []
    assert len(_scan_strings_and_comments(text)[1]) == 1


def test_scan_mixed_and_empty():
    strings, comments = _scan_strings_and_comments('string s = "hello"; // "comment"\nchar c = \'x\';')
    assert len(strings) == 2 and len(comments) == 1
    assert _scan_strings_and_comments("int x = 1;\nint y = 2;") == ([], [])
    assert _scan_strings_and_comments("") == ([], [])


# ── _inside_any（二分查找边界语义） ───────────────────────────────────────


def test_inside_any_boundary_semantics():
    ranges = [_Range(5, 10)]
    assert _inside_any(5, ranges) is True   # start inclusive
    assert _inside_any(10, ranges) is False  # end exclusive
    assert _inside_any(7, ranges) is True
    assert _inside_any(2, ranges) is False


def test_inside_any_multiple_ranges():
    ranges = [_Range(0, 3), _Range(6, 9), _Range(50, 60)]
    assert _inside_any(4, ranges) is False  # 两范围之间
    assert _inside_any(7, ranges) is True
    assert _inside_any(55, ranges) is True
    assert _inside_any(30, ranges) is False
    assert _inside_any(0, ranges) is True
    assert _inside_any(5, []) is False  # 空范围列表


# ── _clean_braces（spec 2a） ──────────────────────────────────────────────


def test_clean_braces_basic_collection():
    assert _clean_braces(["{\n", "}\n"], [], []) == [(1, True), (2, False)]
    assert _clean_braces(["{{}}\n"], [], []) == [(1, True), (1, True), (1, False), (1, False)]
    assert _clean_braces([], [], []) == []


def test_clean_braces_filters_string_and_comment():
    assert _clean_braces(['"{"\n'], [_Range(0, 3)], []) == []
    assert _clean_braces(["// { ignored\n"], [], [_Range(0, 13)]) == []
    assert _clean_braces(["/* {\n", "} */\n"], [], [_Range(0, 9)]) == []


def test_clean_braces_mixed_clean_and_dirty():
    lines = ['{ // "{ not a brace\n', "}\n"]
    braces = _clean_braces(lines, [], [_Range(2, 18)])
    assert braces == [(1, True), (2, False)]


# ── _clean_hits（spec 2b） ────────────────────────────────────────────────


def test_clean_hits_collects_and_filters():
    enum_reverse = {"CARDRACE": 200, "GOOD": 1, "BAD": 2, "ALSO_GOOD": 3, "AAA": 1, "BBB": 2, "CCC": 3}
    # 普通代码命中（tag_id, line_no, enum_name）
    assert _clean_hits("GAME_TAG.CARDRACE", [], [], enum_reverse) == [(200, 1, "CARDRACE")]
    # 字符串/注释内过滤
    assert _clean_hits('"GAME_TAG.CARDRACE"', [_Range(0, 20)], [], enum_reverse) == []
    assert _clean_hits("// GAME_TAG.CARDRACE", [], [_Range(0, 20)], enum_reverse) == []
    # 未知枚举名跳过
    assert _clean_hits("GAME_TAG.UNKNOWN_TAG", [], [], enum_reverse) == []
    assert _clean_hits("", [], [], enum_reverse) == []


def test_clean_hits_multiline_and_mixed():
    enum_reverse = {"AAA": 1, "BBB": 2, "CCC": 3, "GOOD": 1, "BAD": 2, "ALSO_GOOD": 3}
    hits = _clean_hits("GAME_TAG.AAA\nGAME_TAG.BBB\nGAME_TAG.CCC", [], [], enum_reverse)
    assert hits == [(1, 1, "AAA"), (2, 2, "BBB"), (3, 3, "CCC")]
    text = 'GAME_TAG.GOOD "GAME_TAG.BAD" GAME_TAG.ALSO_GOOD'
    hits = _clean_hits(text, [_Range(14, 28)], [], enum_reverse)
    assert [h[2] for h in hits] == ["GOOD", "ALSO_GOOD"]


# ── _build_scopes（spec 2c） ──────────────────────────────────────────────


def test_build_scopes_simple_pairing():
    lines = ["void Foo()\n", "{\n", "    int x = 1;\n", "}\n"]
    scopes = _build_scopes([(2, True), (4, False)], lines)
    assert len(scopes) == 1
    s = scopes[0]
    assert (s.depth_before, s.start_line, s.end_line, s.sig_start, s.parent) == (0, 2, 4, 1, None)


def test_build_scopes_nested():
    lines = ["void Outer()\n", "{\n", "    if (cond)\n", "    {\n",
             "        doWork();\n", "    }\n", "}\n"]
    scopes = _build_scopes([(2, True), (4, True), (6, False), (7, False)], lines)
    inner = [s for s in scopes if s.depth_before == 1][0]
    outer = [s for s in scopes if s.depth_before == 0][0]
    assert (inner.start_line, inner.end_line) == (4, 6)
    assert (outer.start_line, outer.end_line) == (2, 7)
    # 当前实现 parent 恒 None：scope 在 pop 时创建，子先于父入表
    assert inner.parent is None and outer.parent is None


def test_build_scopes_expression_bodied_member():
    scopes = _build_scopes([], ["int Foo() => 42;\n"])
    assert len(scopes) == 1
    s = scopes[0]
    assert (s.depth_before, s.start_line, s.end_line) == (-1, 1, 1)


def test_build_scopes_plain_line_without_arrow_or_brace_no_scope():
    """反向（spec 2c）：无括号、无 => 的普通行不产生 scope。"""
    assert _build_scopes([], ["int x = 5;\n", "var y = a + b;\n"]) == []


def test_build_scopes_unclosed_brace_dropped():
    assert _build_scopes([(2, True)], ["void Foo()\n", "{\n", "    // no close\n"]) == []
    assert _build_scopes([], []) == []


def test_build_scopes_sig_start_backtracking():
    # 向上回溯收集签名：跳空行、遇前一个闭合 } 停止
    lines = ["\n", "    void Bar()\n", "    {\n", "        work();\n", "    }\n"]
    assert _build_scopes([(3, True), (5, False)], lines)[0].sig_start == 2

    lines = ["}\n", "void Foo()\n", "{\n", "    work();\n", "}\n"]
    assert _build_scopes([(3, True), (5, False)], lines)[0].sig_start == 2


# ── _find_scope（spec 2d：snippet 最深 / title 最浅 + 跳过规则） ──────────


def test_find_scope_basic_selection():
    s = _Scope(0, 1, 10, 1, None)
    assert _find_scope(5, [s], file_len=20) == (s, s)
    assert _find_scope(2, [_Scope(0, 5, 10, 5, None)], file_len=20) == (None, None)
    assert _find_scope(5, [], file_len=10) == (None, None)


def test_find_scope_deepest_snippet_shallowest_title():
    outer = _Scope(0, 1, 20, 1, None)
    inner = _Scope(1, 5, 10, 5, outer)
    snippet, title = _find_scope(7, [outer, inner], file_len=30)
    assert snippet is inner
    assert title is outer


def test_find_scope_root_and_tiny_skipped():
    # 根 scope（>80% 文件）跳过
    big = _Scope(0, 1, 9, 1, None)          # body 9 > 10*0.8
    small = _Scope(1, 5, 8, 5, big)         # body 4 = MIN_BODY_LINES
    snippet, title = _find_scope(6, [big, small], file_len=10)
    assert snippet is small and title is small


def test_find_scope_only_tiny_scope_falls_back_to_itself():
    """唯一候选 body<4：主选路全跳过 → 兜底路取最外非根 → title 回落为 snippet。"""
    tiny = _Scope(0, 1, 3, 1, None)  # body 3 < MIN_BODY_LINES(4)
    snippet, title = _find_scope(2, [tiny], file_len=10)
    assert snippet is tiny
    assert title is tiny


def test_find_scope_four_level_nesting():
    s0 = _Scope(0, 1, 100, 1, None)   # body 100 > 110*0.8 → 根跳过
    s1 = _Scope(1, 10, 90, 10, s0)    # body 81 ≤ 88 → 合格
    s2 = _Scope(2, 20, 50, 20, s1)
    s3 = _Scope(3, 30, 40, 30, s2)    # body 11 ≥ 4
    snippet, title = _find_scope(35, [s0, s1, s2, s3], file_len=110)
    assert snippet is s3  # 最深合格
    assert title is s1    # 最浅合格（类级——title 指向方法/类签名）


# ── _extract（spec 2e；200 行上限为 spec hop 待裁决，见文件头） ──────────


def test_extract_with_scope_uses_signature_to_end():
    lines = ["void Foo()\n", "{\n", "    int x = 1;\n", "    GAME_TAG.CARDRACE\n", "}\n"]
    code, start, end = _extract(lines, hit_line=4, scope=_Scope(0, 2, 5, 1, None))
    assert (start, end) == (1, 5)
    assert "void Foo()" in code and "GAME_TAG.CARDRACE" in code


def test_extract_no_scope_grows_until_blank_line():
    lines = ["\n", "    // context before\n", "    GAME_TAG.CARDRACE\n",
             "    // context after\n", "\n"]
    code, start, end = _extract(lines, hit_line=3, scope=None)
    assert (start, end) == (2, 4)
    assert "context before" in code and "context after" in code

    # 文件首/尾边界
    _, start, _ = _extract(["GAME_TAG.CARDRACE\n", "    next\n"], hit_line=1, scope=None)
    assert start == 1
    _, _, end = _extract(["    prev\n", "GAME_TAG.CARDRACE\n"], hit_line=2, scope=None)
    assert end == 2

    # 上下空行截断
    lines = ["\n", "    before\n", "    HIT\n", "    after\n", "\n", "    far\n"]
    _, start, end = _extract(lines, hit_line=3, scope=None)
    assert (start, end) == (2, 4)


def test_extract_returns_1based():
    lines = ["line1\n", "line2\n", "line3\n"]
    _, start, end = _extract(lines, hit_line=2, scope=_Scope(-1, 2, 2, 1, None))
    assert 1 <= start <= end


# ── run() 集成（spec 2f 合并 / GAME_TAG.cs 首条 / 幂等 / warn-fatal 场景） ─


_FOO_CS = (
    "using System;\n"
    "namespace Ns\n"
    "{\n"
    "    public class Foo\n"
    "    {\n"
    "        public void Work()\n"
    "        {\n"
    "            var a = GAME_TAG.AAA;\n"
    "            var b = GAME_TAG.AAA;\n"
    "            var other = GAME_TAG.BBB;\n"
    "        }\n"
    "    }\n"
    "}\n"
)

_GAME_TAG_CS = (
    "public enum GAME_TAG\n"
    "{\n"
    "    AAA = 1,\n"
    "    BBB = 2,\n"
    "}\n"
)


def _run_pipeline(tmp_path, fresh=False, full_cs=True, enum_result=None, foo_cs=None):
    import logging as _logging

    full_cs_dir = tmp_path / "full_cs"
    if full_cs:
        full_cs_dir.mkdir()
        (full_cs_dir / "Foo.cs").write_text(foo_cs or _FOO_CS, encoding="utf-8")
        (full_cs_dir / "GAME_TAG.cs").write_text(_GAME_TAG_CS, encoding="utf-8")
    out = tmp_path / "tag_code_refs.toml"

    logger = _logging.getLogger("pipeline-test")
    logger.handlers.clear()
    logger.addHandler(_logging.NullHandler())
    logger.propagate = False

    with patch.object(cr_main, "get_current_version", return_value=("1.0", "abc")), \
         patch.object(cr_main, "toml_is_fresh", return_value=fresh), \
         patch.object(cr_main, "FULL_CS_DIR", full_cs_dir if full_cs else tmp_path / "missing"), \
         patch.object(cr_main, "OUTPUT_PATH", out), \
         patch.object(cr_main, "setup_logger", return_value=logger), \
         patch.object(enum_extractor, "extract",
                      return_value=enum_result if enum_result is not None else {1: "AAA", 2: "BBB"}):
        try:
            cr_main.run()
            exit_code = None
        except SystemExit as e:
            exit_code = e.code
    return out, exit_code


def test_run_integration_merge_and_enum_first_section(tmp_path):
    out, exit_code = _run_pipeline(tmp_path)
    assert exit_code == 0
    import tomllib
    data = tomllib.loads(out.read_text(encoding="utf-8"))
    assert data["metadata"]["version"] == "1.0"
    assert data["metadata"]["core_hash"] == "abc"

    aaa = data["1"]["sections"]
    # GAME_TAG.cs 枚举定义 = 每个 tag 的第一条 section（spec 2f）
    assert aaa[0]["file"] == "GAME_TAG.cs"
    assert aaa[0]["lines"] == [3]  # "AAA = 1," 所在行
    # 同文件相邻命中（间距 1 ≤ 2）合并为一条：line 8 + 9
    assert aaa[1]["file"] == "Foo.cs"
    assert aaa[1]["lines"] == [8, 9]
    assert aaa[1]["snippet_start"] <= 8 and aaa[1]["snippet_end"] >= 9
    assert aaa[1]["title"].startswith("Foo.cs")

    bbb = data["2"]["sections"]
    assert bbb[0]["file"] == "GAME_TAG.cs"
    assert bbb[1]["file"] == "Foo.cs"
    assert bbb[1]["lines"] == [10]
    assert set(bbb[1]) == {"file", "lines", "snippet_start", "snippet_end", "title"}
    assert bbb[1]["snippet_start"] <= 10 <= bbb[1]["snippet_end"]


def _gap_cs(gap):
    """两个 AAA 引用间隔 gap 行的 Foo.cs（引用行号差 = gap + 1）。"""
    filler = "".join(f"        var f{i} = 0;\n" for i in range(gap))
    return (
        "namespace Ns\n"
        "{\n"
        "    public class Foo\n"
        "    {\n"
        "        public void Work()\n"
        "        {\n"
        "            var a = GAME_TAG.AAA;\n"
        + filler +
        "            var b = GAME_TAG.AAA;\n"
        "        }\n"
        "    }\n"
        "}\n"
    )


def test_run_merge_boundary_distance_two_merges(tmp_path):
    """spec 2f 边界含侧：命中行号差恰 2 → 合并为一条 section。"""
    out, _ = _run_pipeline(tmp_path, foo_cs=_gap_cs(1))
    sections = tomllib.loads(out.read_text(encoding="utf-8"))["1"]["sections"]
    foo = [s for s in sections if s["file"] == "Foo.cs"]
    assert len(foo) == 1
    assert foo[0]["lines"] == [7, 9]  # 行号差 2 ≤ 2 → 合并


def test_run_merge_boundary_distance_three_splits(tmp_path):
    """spec 2f 边界外：命中行号差 3 → 各自独立 section。"""
    out, _ = _run_pipeline(tmp_path, foo_cs=_gap_cs(2))
    sections = tomllib.loads(out.read_text(encoding="utf-8"))["1"]["sections"]
    foo = [s for s in sections if s["file"] == "Foo.cs"]
    assert len(foo) == 2
    assert foo[0]["lines"] == [7]
    assert foo[1]["lines"] == [10]  # 行号差 3 > 2 → 不合并


def test_run_fresh_skips_rebuild(tmp_path):
    out, exit_code = _run_pipeline(tmp_path, fresh=True)
    assert exit_code == 0
    assert not out.exists()  # 幂等命中 → 不写文件


def test_run_missing_full_cs_writes_empty(tmp_path):
    out, exit_code = _run_pipeline(tmp_path, full_cs=False)
    assert exit_code == 0
    import tomllib
    data = tomllib.loads(out.read_text(encoding="utf-8"))
    assert set(data) == {"metadata"}  # warn + 空 TOML


def test_run_enum_failure_fatal(tmp_path):
    out, exit_code = _run_pipeline(tmp_path, enum_result=enum_extractor._err("crashed"))
    assert exit_code not in (None, 0, 2)  # fatal
    assert not out.exists()
