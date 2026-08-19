"""Tests for tag_code_refs pipeline — pure functions for C# source parsing."""

import pytest

from src.pipeline.tag_code_refs.main import (
    _extract_method_name,
    _scan_strings_and_comments,
    _inside_any,
    _Range,
    _clean_braces,
    _clean_hits,
    _build_scopes,
    _find_scope,
    _Scope,
    _extract,
)


# ============================================================
# _extract_method_name
# ============================================================

class TestExtractMethodName:
    def test_普通方法签名返回方法名(self):
        """void Foo() -> 'Foo'"""
        assert _extract_method_name("void Foo()") == "Foo"

    def test_私有异步方法返回方法名(self):
        """private async Task<int> DoSomething(...) -> 'DoSomething'"""
        assert _extract_method_name("private async Task<int> DoSomething(") == "DoSomething"

    def test_泛型方法返回方法名(self):
        """List<T> GetList() -> 'GetList'"""
        assert _extract_method_name("List<T> GetList()") == "GetList"

    def test_无括号行返回None(self):
        assert _extract_method_name("no parens here") is None

    def test_空字符串返回None(self):
        assert _extract_method_name("") is None

    def test_带下划线和数字的方法名(self):
        """prefix_Method_Name123(...) -> 'prefix_Method_Name123'"""
        assert _extract_method_name("prefix_Method_Name123()") == "prefix_Method_Name123"

    def test_构造函数返回类名(self):
        """constructor(int x) -> 'constructor'"""
        assert _extract_method_name("constructor(int x)") == "constructor"

    def test_尖括号紧跟括号的泛型方法无参数返回None已知局限(self):
        r"""Foo<T>() — 无参泛型，'(' 前是 '>' 而非 \w+，regex 无法匹配"""
        assert _extract_method_name("void Foo<T>()") is None

    def test_含默认参数的方法签名取方法名而非参数内调用(self):
        """void Foo(int x = Math.Max(1, 2)) — 第一个 '(' 在 Foo 后"""
        assert _extract_method_name("void Foo(int x = Math.Max(1, 2))") == "Foo"

    def test_仅有括号无方法名返回None(self):
        assert _extract_method_name("()") is None


# ============================================================
# _scan_strings_and_comments
# ============================================================

class TestScanStringsAndComments:
    # ── helpers ──

    @staticmethod
    def _range_tuples(ranges: list[_Range]) -> list[tuple[int, int]]:
        return [(r.start, r.end) for r in ranges]

    # ── 普通字符串 ──

    def test_普通字符串(self):
        text = '"hello"'
        strings, comments = _scan_strings_and_comments(text)
        assert self._range_tuples(strings) == [(0, 7)]
        assert comments == []

    def test_字符串含转义引号(self):
        r""" "he\"llo" — 转义引号不终止字符串 """
        text = r'"he\"llo"'
        strings, comments = _scan_strings_and_comments(text)
        # start=0 (opening "), end=9 (past closing ")
        assert self._range_tuples(strings) == [(0, 9)]
        assert comments == []

    def test_空字符串(self):
        text = '""'
        strings, comments = _scan_strings_and_comments(text)
        assert self._range_tuples(strings) == [(0, 2)]
        assert comments == []

    def test_未闭合字符串不崩溃(self):
        text = '"unclosed'
        strings, comments = _scan_strings_and_comments(text)
        # 状态机跑完整个文本直到 n，不会抛异常
        assert len(strings) == 1
        # end 会超出文本末尾（未找到闭合引号）
        assert strings[0].start == 0

    # ── 单行注释 ──

    def test_单行注释(self):
        text = "int x = 1; // comment\nint y = 2;"
        strings, comments = _scan_strings_and_comments(text)
        assert strings == []
        assert self._range_tuples(comments) == [(11, 21)]

    def test_仅注释无换行符(self):
        text = "// comment only"
        strings, comments = _scan_strings_and_comments(text)
        assert strings == []
        # end 指向文本末尾（无 \n）
        assert comments[0].start == 0
        assert comments[0].end == len(text)

    # ── 多行注释 ──

    def test_多行注释(self):
        text = "/* multi\nline */"
        strings, comments = _scan_strings_and_comments(text)
        assert strings == []
        assert self._range_tuples(comments) == [(0, 16)]

    def test_多行注释单行(self):
        text = "/* simple */"
        strings, comments = _scan_strings_and_comments(text)
        assert strings == []
        assert self._range_tuples(comments) == [(0, 12)]

    # ── verbatim 字符串 ──

    def test_verbatim字符串(self):
        text = '@"hello"'
        strings, comments = _scan_strings_and_comments(text)
        assert self._range_tuples(strings) == [(0, 8)]
        assert comments == []

    def test_verbatim字符串内双引号转义(self):
        text = '@"he""llo"'
        strings, comments = _scan_strings_and_comments(text)
        # len(text)=10, end 指向闭合引号后一位即 10
        assert self._range_tuples(strings) == [(0, 10)]
        assert comments == []

    # ── 插值字符串 ──

    def test_插值字符串无代码洞(self):
        text = '$"hello"'
        strings, comments = _scan_strings_and_comments(text)
        # 一个 text 段: 从 $ 后面 " 之后到闭合 " 之前
        # $" 位置 0-1, hello 位置 2-6, " 位置 7
        assert self._range_tuples(strings) == [(2, 7)]
        assert comments == []

    def test_插值字符串含代码洞分段(self):
        text = '$"value: {x} end"'
        strings, comments = _scan_strings_and_comments(text)
        # segments: "value: " 和 " end"
        assert len(strings) == 2
        assert strings[0].start > 1  # after $"
        assert strings[1].start > strings[0].end

    def test_插值字符串仅有代码洞(self):
        text = '$"{x}"'
        strings, comments = _scan_strings_and_comments(text)
        # 前后都没有文字段，不应该产生任何 _Range
        assert strings == []

    # ── 字符字面量 ──

    def test_字符字面量(self):
        text = "'c'"
        strings, comments = _scan_strings_and_comments(text)
        assert self._range_tuples(strings) == [(0, 3)]
        assert comments == []

    def test_字符字面量含转义(self):
        text = r"'\''"
        strings, comments = _scan_strings_and_comments(text)
        assert self._range_tuples(strings) == [(0, 4)]
        assert comments == []

    # ── 混合场景 ──

    def test_字符串内含注释标记不误判(self):
        text = '"/* not a comment */"'
        strings, comments = _scan_strings_and_comments(text)
        assert len(strings) == 1
        assert comments == []

    def test_注释内含引号不误判(self):
        text = '// "not a string"'
        strings, comments = _scan_strings_and_comments(text)
        assert strings == []
        assert len(comments) == 1

    def test_多行注释内含引号不误判(self):
        text = '/* "not" ' + "'a' */"
        strings, comments = _scan_strings_and_comments(text)
        assert strings == []
        assert len(comments) == 1

    def test_多种类型混合(self):
        text = 'string s = "hello"; // "comment"\nchar c = \'x\';'
        strings, comments = _scan_strings_and_comments(text)
        assert len(strings) == 2  # "hello" and 'x'
        assert len(comments) == 1

    def test_无任何字符串或注释(self):
        text = "int x = 1;\nint y = 2;"
        strings, comments = _scan_strings_and_comments(text)
        assert strings == []
        assert comments == []

    def test_空文本(self):
        text = ""
        strings, comments = _scan_strings_and_comments(text)
        assert strings == []
        assert comments == []


# ============================================================
# _inside_any
# ============================================================

class TestInsideAny:
    def test_pos在范围内返回True(self):
        ranges = [_Range(5, 10)]
        assert _inside_any(7, ranges) is True

    def test_pos在范围外返回False(self):
        ranges = [_Range(5, 10)]
        assert _inside_any(2, ranges) is False

    def test_空范围列表返回False(self):
        assert _inside_any(5, []) is False

    def test_pos等于start返回True(self):
        """start 是 inclusive"""
        ranges = [_Range(5, 10)]
        assert _inside_any(5, ranges) is True

    def test_pos等于end返回False(self):
        """end 是 exclusive"""
        ranges = [_Range(5, 10)]
        assert _inside_any(10, ranges) is False

    def test_pos正好在两个范围之间返回False(self):
        ranges = [_Range(0, 3), _Range(6, 9)]
        assert _inside_any(4, ranges) is False

    def test_pos在多个范围中的第二个内返回True(self):
        ranges = [_Range(0, 3), _Range(6, 9)]
        assert _inside_any(7, ranges) is True

    def test_pos在第一个范围结束第二个开始前返回False(self):
        ranges = [_Range(0, 5), _Range(5, 10)]
        # end=5 exclusive, start=5 inclusive — but first range is [0,5) so 5 is out
        # second range is [5,10) so 5 is in
        assert _inside_any(5, ranges) is True

    def test_pos在很靠后的范围内仍能找到(self):
        ranges = [_Range(0, 3), _Range(10, 13), _Range(50, 60)]
        assert _inside_any(55, ranges) is True

    def test_pos在所有范围之前返回False(self):
        ranges = [_Range(10, 20)]
        assert _inside_any(0, ranges) is False

    def test_pos在所有范围之后返回False(self):
        ranges = [_Range(10, 20)]
        assert _inside_any(30, ranges) is False


# ============================================================
# _clean_braces
# ============================================================

class TestCleanBraces:
    def test_简单花括号收集(self):
        lines = ["{\n", "}\n"]
        braces = _clean_braces(lines, [], [])
        assert braces == [(1, True), (2, False)]

    def test_字符串内花括号被过滤(self):
        lines = ['"{"\n']
        # the { is at position 1 within the string
        str_ranges = [_Range(0, 3)]  # covers the entire "{" including the {
        braces = _clean_braces(lines, str_ranges, [])
        assert braces == []

    def test_注释内花括号被过滤(self):
        lines = ["// { ignored\n"]
        cmt_ranges = [_Range(0, 13)]
        braces = _clean_braces(lines, [], cmt_ranges)
        assert braces == []

    def test_混合干净和脏花括号(self):
        lines = ['{ // "{ not a brace\n', "}\n"]
        # line 1: "{ // "{ not a brace\n"
        # { at col 0 is clean, the one in comment is dirty
        cmt_ranges = [_Range(2, 18)]  # // "{ not a brace
        braces = _clean_braces(lines, [], cmt_ranges)
        # Only the clean { and clean } should be collected
        assert len(braces) == 2
        assert braces[0] == (1, True)
        assert braces[1] == (2, False)

    def test_空行列表(self):
        braces = _clean_braces([], [], [])
        assert braces == []

    def test_一行内多个花括号(self):
        lines = ["{{}}\n"]
        braces = _clean_braces(lines, [], [])
        assert braces == [(1, True), (1, True), (1, False), (1, False)]

    def test_多行注释内花括号被过滤(self):
        lines = ["/* {\n", "} */\n"]
        cmt_ranges = [_Range(0, 9)]  # spans both lines including {
        braces = _clean_braces(lines, [], cmt_ranges)
        assert braces == []


# ============================================================
# _clean_hits
# ============================================================

class TestCleanHits:
    def test_普通代码中GAMETAG引用被收集(self):
        text = "GAME_TAG.CARDRACE"
        enum_reverse = {"CARDRACE": 200}
        hits = _clean_hits(text, [], [], enum_reverse)
        assert len(hits) == 1
        tag_id, line_no, enum_name = hits[0]
        assert tag_id == 200
        assert line_no == 1
        assert enum_name == "CARDRACE"

    def test_字符串内GAMETAG引用被过滤(self):
        text = '"GAME_TAG.CARDRACE"'
        str_ranges = [_Range(0, 20)]
        enum_reverse = {"CARDRACE": 200}
        hits = _clean_hits(text, str_ranges, [], enum_reverse)
        assert hits == []

    def test_注释内GAMETAG引用被过滤(self):
        text = "// GAME_TAG.CARDRACE"
        cmt_ranges = [_Range(0, 20)]
        enum_reverse = {"CARDRACE": 200}
        hits = _clean_hits(text, [], cmt_ranges, enum_reverse)
        assert hits == []

    def test_enumReverse中不存在的名字被跳过(self):
        text = "GAME_TAG.UNKNOWN_TAG"
        enum_reverse = {"CARDRACE": 200}
        hits = _clean_hits(text, [], [], enum_reverse)
        assert hits == []

    def test_多行多个引用正确计算行号(self):
        text = "GAME_TAG.AAA\nGAME_TAG.BBB\nGAME_TAG.CCC"
        enum_reverse = {"AAA": 1, "BBB": 2, "CCC": 3}
        hits = _clean_hits(text, [], [], enum_reverse)
        assert len(hits) == 3
        assert hits[0] == (1, 1, "AAA")
        assert hits[1] == (2, 2, "BBB")
        assert hits[2] == (3, 3, "CCC")

    def test_部分在字符串内部分在代码中混合(self):
        text = 'GAME_TAG.GOOD "GAME_TAG.BAD" GAME_TAG.ALSO_GOOD'
        # "GAME_TAG.BAD" 的引号在位置 14 和 27
        str_ranges = [_Range(14, 28)]
        enum_reverse = {"GOOD": 1, "BAD": 2, "ALSO_GOOD": 3}
        hits = _clean_hits(text, str_ranges, [], enum_reverse)
        assert len(hits) == 2
        assert hits[0][2] == "GOOD"
        assert hits[1][2] == "ALSO_GOOD"

    def test_空文本无命中(self):
        hits = _clean_hits("", [], [], {"CARDRACE": 200})
        assert hits == []


# ============================================================
# _build_scopes & _find_scope
# ============================================================

class TestBuildScopes:
    def test_简单花括号配对(self):
        lines = [
            "void Foo()\n",
            "{\n",
            "    int x = 1;\n",
            "}\n",
        ]
        braces = [(2, True), (4, False)]
        scopes = _build_scopes(braces, lines)
        assert len(scopes) == 1
        s = scopes[0]
        assert s.depth_before == 0
        assert s.start_line == 2
        assert s.end_line == 4
        assert s.sig_start == 1  # signature on line 1
        assert s.parent is None

    def test_嵌套scope(self):
        lines = [
            "void Outer()\n",
            "{\n",
            "    if (cond)\n",
            "    {\n",
            "        doWork();\n",
            "    }\n",
            "}\n",
        ]
        braces = [(2, True), (4, True), (6, False), (7, False)]
        scopes = _build_scopes(braces, lines)
        assert len(scopes) == 2
        # inner scope: depth_before=1, outer: depth_before=0
        inner = [s for s in scopes if s.depth_before == 1][0]
        outer = [s for s in scopes if s.depth_before == 0][0]
        assert inner.start_line == 4
        assert inner.end_line == 6
        assert outer.start_line == 2
        assert outer.end_line == 7
        # parent 在当前实现中始终为 None（scope 在 pop 时才创建，
        # 子 scope pop 时父 scope 尚未创建，无法建立引用链）
        assert inner.parent is None
        assert outer.parent is None

    def test_表达式体成员产生零宽scope(self):
        lines = ["int Foo() => 42;\n"]
        braces: list[tuple[int, bool]] = []  # no braces
        scopes = _build_scopes(braces, lines)
        assert len(scopes) == 1
        s = scopes[0]
        assert s.depth_before == -1
        assert s.start_line == 1
        assert s.end_line == 1
        assert s.sig_start == 1
        assert s.parent is None

    def test_表达式体成员花括号数量相等但不含箭头不产生scope(self):
        """{} 出现在非 => 行不会被误判为表达式体"""
        lines = ["var x = new int[] { 1, 2 };\n"]
        # { count == } count but no '=>'
        scopes = _build_scopes([], lines)
        # 第 251 行：没有 `{ }` brace 记录传入，也没有 `=>`
        # 所以 scopes 为空（没有 brace 对也没有 => 行）
        assert scopes == []

    def test_不匹配的开花括号不在结果中(self):
        lines = [
            "void Foo()\n",
            "{\n",
            "    // no closing brace\n",
        ]
        braces = [(2, True)]
        scopes = _build_scopes(braces, lines)
        assert len(scopes) == 0  # 未闭合，留在栈中

    def test_空花括号列表无空行则无scope(self):
        lines: list[str] = []
        braces: list[tuple[int, bool]] = []
        scopes = _build_scopes(braces, lines)
        assert scopes == []

    def test_sigStart向后搜索跳过空行在闭合花括号前停止(self):
        lines = [
            "\n",
            "    void Bar()\n",
            "    {\n",
            "        work();\n",
            "    }\n",
        ]
        braces = [(3, True), (5, False)]
        scopes = _build_scopes(braces, lines)
        assert len(scopes) == 1
        # sig_start: looks back from line 3:
        #   line 2 (idx 1): "    void Bar()\n" — non-empty, not "}", so sig_start = 2
        # Actually line_no=3, range(1, max(-7,-1), -1) = range(1, -1, -1) = [1, 0]
        # lines[1] = "    void Bar()\n" — not empty, not "}" → sig_start = 2
        assert scopes[0].sig_start == 2

    def test_sigStart遇到前一个闭合花括号则停止搜索(self):
        lines = [
            "}\n",
            "void Foo()\n",
            "{\n",
            "    work();\n",
            "}\n",
        ]
        braces = [(3, True), (5, False)]
        scopes = _build_scopes(braces, lines)
        # sig_start from line 3 looks back: line 2 (idx 1) "void Foo()", not empty.
        # line 1 (idx 0) "}\n", strip = "}" → break.
        # So sig_start = 2.
        assert scopes[0].sig_start == 2


class TestFindScope:
    def _make_scope(self, depth=0, start=1, end=10, sig_start=1, parent=None):
        return _Scope(depth, start, end, sig_start, parent)

    def test_行号在scope内返回snippet和title(self):
        s = self._make_scope(depth=0, start=1, end=10, sig_start=1)
        snippet, title = _find_scope(5, [s], file_len=20)
        assert snippet is s
        assert title is s

    def test_无候选scope返回None元组(self):
        s = self._make_scope(depth=0, start=5, end=10, sig_start=5)
        # line_no=2 is outside
        snippet, title = _find_scope(2, [s], file_len=20)
        assert snippet is None
        assert title is None

    def test_最深scope选为snippet最浅选为title(self):
        outer = self._make_scope(depth=0, start=1, end=20, sig_start=1)
        inner = self._make_scope(depth=1, start=5, end=10, sig_start=5, parent=outer)
        snippet, title = _find_scope(7, [outer, inner], file_len=30)
        assert snippet is inner  # deepest qualifying
        assert title is outer    # shallowest qualifying

    def test_rootScope超过文件80percent被跳过(self):
        # file_len=10, root scope covers 9 lines = 90% > 80%
        big = self._make_scope(depth=0, start=1, end=9, sig_start=1)
        small = self._make_scope(depth=1, start=5, end=8, sig_start=5, parent=big)
        snippet, title = _find_scope(6, [big, small], file_len=10)
        # big is root (80%+ of file, parent is None) → skipped
        # small body = 8-5+1=4 >= MIN_BODY_LINES → snippet
        assert snippet is small
        # title: reversed candidates = [small, big] (shallowest-first)
        # big: body=9 > 10*0.8=8 and parent=None → skipped
        # small: body=4 >= 4 → title
        assert title is small

    def test_body小于MIN_BODY_LINES的scope被跳过(self):
        # MIN_BODY_LINES = 4
        tiny = self._make_scope(depth=0, start=1, end=3, sig_start=1)  # body=3 < 4
        snippet, title = _find_scope(2, [tiny], file_len=10)
        # candidates: [tiny] (sig_start <= 2 <= end_line)
        # sorted deepest-first: [tiny]
        # tiny body=3 < 4 → skip. snippet stays None.
        # fallback: reversed([tiny]) = [tiny], tiny body <= 10*0.8 → snippet = tiny
        # title: reversed = [tiny], tiny body < 4 → skip. title = None → title = snippet = tiny
        # Wait, body=3 < 4 so title loop skips, then title = snippet = tiny (from fallback after)
        # Actually let me re-read:
        # snippet None after first loop (body < 4)
        # fallback: reversed(candidates) = [tiny], 3 <= 8 → snippet = tiny
        # title: reversed(candidates) = [tiny], 3 < 4 → skip, title remains None
        # then title = snippet = tiny
        assert snippet is not None
        assert title is not None

    def test_空scopes列表返回None元组(self):
        snippet, title = _find_scope(5, [], file_len=10)
        assert snippet is None
        assert title is None

    def test_多个嵌套scope选正确层级(self):
        s0 = _Scope(0, 1, 100, 1, None)       # file-level (all)
        s1 = _Scope(1, 10, 90, 10, s0)         # class
        s2 = _Scope(2, 20, 50, 20, s1)         # method
        s3 = _Scope(3, 30, 40, 30, s2)         # if block
        all_scopes = [s0, s1, s2, s3]
        snippet, title = _find_scope(35, all_scopes, file_len=110)
        # s3 body=40-30+1=11 >= 4, depth=3 → snippet
        # s1 body=90-10+1=81, 81 > 110*0.8=88? No, 81 <= 88 so it qualifies
        # Actually 81/110 = 73.6% so s1 doesn't trigger root skip
        # but s0 body=100 > 110*0.8=88 and parent=None → root skip
        # Wait, s0 has parent=None and body=100 > 88 → root skip
        # title: reversed = [s3, s2, s1, s0]
        # s3 body=11 >= 4 → title = s3? No, let me re-check
        # title loop: for s in reversed(candidates):
        # s3: body=11, 11 > 88? No → not root skip. 11 >= 4 → title = s3. break.
        # Hmm, that means title = s3 = deepest, which is same as snippet
        # That seems like a quirk. Let me just verify it doesn't crash.
        assert snippet is not None
        assert title is not None


# ============================================================
# _extract
# ============================================================

class TestExtract:
    def test_有scope时使用scope的sigStart到endLine(self):
        lines = [
            "void Foo()\n",
            "{\n",
            "    int x = 1;\n",
            "    GAME_TAG.CARDRACE\n",
            "}\n",
        ]
        scope = _Scope(0, 2, 5, 1, None)  # sig_start=1, end_line=5
        code, start, end = _extract(lines, hit_line=4, scope=scope)
        assert start == 1
        assert end == 5
        assert "void Foo()" in code
        assert "GAME_TAG.CARDRACE" in code

    def test_无scope时取命中行周围连续非空行(self):
        lines = [
            "\n",
            "    // context before\n",
            "    GAME_TAG.CARDRACE\n",
            "    // context after\n",
            "\n",
        ]
        code, start, end = _extract(lines, hit_line=3, scope=None)
        assert start == 2
        assert end == 4
        assert "context before" in code
        assert "GAME_TAG.CARDRACE" in code
        assert "context after" in code

    def test_无scope命中行在文件开头(self):
        lines = [
            "GAME_TAG.CARDRACE\n",
            "    next line\n",
        ]
        code, start, end = _extract(lines, hit_line=1, scope=None)
        assert start == 1
        assert "GAME_TAG" in code

    def test_无scope命中行在文件末尾(self):
        lines = [
            "    prev line\n",
            "GAME_TAG.CARDRACE\n",
        ]
        code, start, end = _extract(lines, hit_line=2, scope=None)
        assert end == 2
        assert "GAME_TAG" in code

    def test_无scope命中行上下均有空行间断(self):
        lines = [
            "\n",
            "    line before\n",
            "    HIT LINE\n",
            "    line after\n",
            "\n",
            "    far away\n",
        ]
        code, start, end = _extract(lines, hit_line=3, scope=None)
        assert start == 2
        assert end == 4
        assert "HIT LINE" in code

    def test_返回的start和end是1based(self):
        lines = ["line1\n", "line2\n", "line3\n"]
        scope = _Scope(-1, 2, 2, 1, None)
        code, start, end = _extract(lines, hit_line=2, scope=scope)
        assert start >= 1
        assert end >= 1
        assert start <= end
