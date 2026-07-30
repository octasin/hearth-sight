"""搜索查询语言 — 第一遍结构解析。

纯函数，不读文件、不查数据库。
lark LALR 编译一次（模块级单例），逐单元解析 + 错误恢复。
"""

import re
import lark

# ── 预处理 ───────────────────────────────────────────────────────────────────

_SENTINEL = '\u00b6'  # ¶ — OR 哨兵

_QUOTE_PAIRS = {
    '"': '"', '\u201c': '\u201d', '\u201d': '\u201c',
    '\u201e': '\u201d', '\u00ab': '\u00bb',
}


def _spaces_to_sentinel(text: str) -> str:
    """空格→¶。引号内原样保留；「」内递归处理（不跟踪嵌套深度）。"""
    result, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]

        # 引号内：原样保留到闭合
        if ch in _QUOTE_PAIRS:
            close = _QUOTE_PAIRS[ch]
            result.append(ch); i += 1
            while i < n:
                c = text[i]
                result.append(c); i += 1
                if c == close:
                    break
            continue

        # 「」内：递归处理空格→¶
        if ch == '\u300c':
            result.append(ch); i += 1; inner_start = i
            while i < n:
                if text[i] == '\u300d':
                    break
                i += 1
            inner_end = i
            inner = text[inner_start:inner_end]
            result.append(_spaces_to_sentinel(inner))
            if inner_end < n:
                result.append('\u300d')
            i = inner_end + (1 if inner_end < n else 0)
            continue

        # 空格 → ¶
        if ch == ' ':
            result.append(_SENTINEL); i += 1
            continue

        result.append(ch); i += 1
    return ''.join(result)


def preprocess(query: str) -> str:
    """预处理：排版空格清理 → 空格→¶。"""
    query = re.sub(r'\s*&\s*', '&', query)
    query = re.sub(r'\s*(:|：)\s*', r'\1', query)
    query = re.sub(r'\s*(!|！)\s*', r'\1', query)
    return _spaces_to_sentinel(query)


# ── 拆分：在顶层分隔符处切开 ─────────────────────────────────────────────────

def _split_raw_query(query: str) -> list[list[str]]:
    """拆分原始查询为 [[unit, ...], [unit, ...]]。

    外层 = OR group（顶层空格），内层 = AND unit（顶层 &）。
    引号和「」内部的分隔符不参与拆分。
    """
    if not query.strip():
        return []

    units = []
    or_groups = []
    buf = []
    i, n = 0, len(query)

    while i < n and query[i] == ' ':
        i += 1

    while i < n:
        ch = query[i]

        # 引号：跳过整个 "..."
        if ch in _QUOTE_PAIRS:
            close = _QUOTE_PAIRS[ch]
            buf.append(ch); i += 1
            while i < n:
                buf.append(query[i])
                if query[i] == close:
                    i += 1
                    break
                i += 1
            continue

        # 「」：跳过整个 「...」
        if ch == '\u300c':
            buf.append(ch); i += 1
            while i < n:
                buf.append(query[i])
                if query[i] == '\u300d':
                    i += 1
                    break
                i += 1
            continue

        # & → AND 分隔符
        if ch == '&':
            text = ''.join(buf).strip()
            if text:
                units.append(text)
                buf = []
            i += 1
            while i < n and query[i] == ' ':
                i += 1
            continue

        # 空格 → OR 分隔符
        if ch == ' ':
            text = ''.join(buf).strip()
            if text:
                units.append(text)
                buf = []
            if units:
                or_groups.append(units)
                units = []
            while i < n and query[i] == ' ':
                i += 1
            continue

        buf.append(ch)
        i += 1

    text = ''.join(buf).strip()
    if text:
        units.append(text)
    if units:
        or_groups.append(units)

    return or_groups


# ── Lark 语法 ────────────────────────────────────────────────────────────────

GRAMMAR = rf"""
?start: query

query:     or_group (_OR or_group)*
or_group:  and_unit ("&" and_unit)*
and_unit:  field_unit
         | text_unit

// field_unit: 字段名 : [可选前导] 值
field_unit: CONTENT ":"  [CONTENT] _SCOPE_OPEN query _SCOPE_CLOSE  -> scope_field
          | CONTENT "：" [CONTENT] _SCOPE_OPEN query _SCOPE_CLOSE -> scope_field
          | CONTENT ":"  (CONTENT* | QUOTED)  -> plain_field
          | CONTENT "：" (CONTENT* | QUOTED)  -> plain_field

text_unit: (CONTENT | QUOTED)+ -> fulltext

// 结构运算符
_OR:          "{_SENTINEL}"
_SCOPE_OPEN:  "\u300c"
_SCOPE_CLOSE: "\u300d"

// 终端
QUOTED:  /"[^"]*"/
CONTENT: /[^{_SENTINEL}&:\u300c\u300d\uff1a"]+/

%ignore " "
"""

_STRUCT_TOKENS = {':', '\uff1a', '\u300c', '\u300d'}


class _Transformer(lark.Transformer):
    """lark parse tree → 结构 AST。"""

    def query(self, items):
        return {"or_groups": items}

    def or_group(self, items):
        return list(items)

    def and_unit(self, items):
        return items[0]

    def fulltext(self, items):
        return {"kind": "fulltext", "value": "".join(str(i) for i in items)}

    def plain_field(self, items):
        name = str(items[0])
        value = "".join(
            str(i) for i in items[1:]
            if not (isinstance(i, lark.Token) and str(i) in _STRUCT_TOKENS)
        )
        return {"kind": "field", "field": name, "value": value}

    def scope_field(self, items):
        name = str(items[0])
        inner = None
        prefix_parts = []

        for item in items[1:]:
            if isinstance(item, dict) and "or_groups" in item:
                inner = item
            elif isinstance(item, str):
                prefix_parts.append(item)

        return {
            "kind": "scope",
            "field": name,
            "prefix": "".join(prefix_parts),
            "inner": inner,
        }

    def CONTENT(self, token):
        return str(token)

    def QUOTED(self, token):
        return str(token)


# ── 模块级单例 ───────────────────────────────────────────────────────────────

_parser = lark.Lark(GRAMMAR, parser="lalr")
_transformer = _Transformer()


# ── 公共 API ─────────────────────────────────────────────────────────────────

def parse_query(query: str) -> dict:
    """解析查询字符串，逐单元独立处理。

    返回:
      {
        "or_groups": [[unit, ...], [unit, ...]],
        "warnings": [{"unit": str, "reason": str}, ...]
      }

    每个 unit: {"kind": "fulltext"|"field"|"scope", ...}
    解析失败的 unit: {"kind": "error", "raw": str, "reason": str}
    """
    warnings = []
    raw_groups = _split_raw_query(query)
    result_groups = []

    for group in raw_groups:
        result_units = []
        for raw_unit in group:
            pp = preprocess(raw_unit)
            try:
                tree = _parser.parse(pp)
                ast = _transformer.transform(tree)
            except lark.UnexpectedInput as e:
                result_units.append({
                    "kind": "error",
                    "raw": raw_unit,
                    "reason": _describe_error(e),
                })
                warnings.append({"unit": raw_unit, "reason": _describe_error(e)})
                continue
            except Exception as e:
                result_units.append({
                    "kind": "error",
                    "raw": raw_unit,
                    "reason": str(e),
                })
                warnings.append({"unit": raw_unit, "reason": str(e)})
                continue

            # 展开单 unit 的 or_groups → 取平为当前 AND group
            if "or_groups" in ast and len(ast["or_groups"]) == 1:
                inner = ast["or_groups"][0]
                if len(inner) == 1:
                    result_units.append(inner[0])
                else:
                    result_units.extend(inner)
            else:
                result_units.append(ast)

        result_groups.append(result_units)

    return {"or_groups": result_groups, "warnings": warnings}


def _describe_error(e: lark.UnexpectedInput) -> str:
    """从 lark 异常提取人类可读的错误描述。"""
    if isinstance(e, lark.UnexpectedToken):
        token = e.token
        if hasattr(token, 'type') and token.type == '$END':
            return "缺少 」或引号未闭合"
        if hasattr(token, 'type') and token.type == '_SCOPE_CLOSE':
            return "多余的 」"
        if hasattr(token, 'type') and token.type == '_SCOPE_OPEN':
            return "无字段名时出现 「"
        if str(token) == '&':
            return "孤立的 &"
        return f"意外语法结构"
    if isinstance(e, lark.UnexpectedCharacters):
        if e.char == '"':
            return "引号未闭合"
        return f"无法识别的字符"
    if isinstance(e, lark.UnexpectedEOF):
        return "缺少 」或引号未闭合"
    return str(e)
