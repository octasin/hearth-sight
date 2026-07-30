"""纯函数——解析数值字段的值表达式。

从 search_old/parser.py 提取，tags.py 的 value_filter 依赖此函数。
"""

import re


def parse_number_value(value: str) -> tuple[str, dict] | None:
    """将数值字段的值字符串解析为 (op, params)。

    Returns None for invalid expressions.

    Valid formats:
      n         → eq
      >n / <n   → gt / lt
      >=n / <=n → gte / lte
      n-m       → between
      n|m|...   → multi-value OR
      null      → tag absent
      n?        → nullable (= n OR absent)
    """
    if value == "null" or value == "null?":
        return ("is_null", {})

    op_match = re.match(r"^(>=|<=|>|<)", value)
    op_prefix = ""
    rest = value
    if op_match:
        op_prefix = op_match.group(1)
        rest = rest[len(op_prefix):]

    parts = rest.split("|")
    if not parts:
        return None

    conditions: list[tuple[str, int, int | None]] = []
    has_nullable = False

    for p in parts:
        atom_nullable = "?" in p
        if atom_nullable:
            p = p.replace("?", "")
            has_nullable = True

        range_match = re.match(r"^(\d+)-(\d+)$", p)
        if range_match:
            a, b = int(range_match.group(1)), int(range_match.group(2))
            conditions.append(("between", a, b))
            continue

        if not re.match(r"^\d+$", p):
            return None

        val = int(p)
        if op_prefix:
            op_map = {">": "gt", "<": "lt", ">=": "gte", "<=": "lte"}
            conditions.append((op_map[op_prefix], val, None))
        else:
            conditions.append(("eq", val, None))

    if not conditions:
        return None

    return ("compound", {
        "conditions": conditions,
        "nullable": has_nullable,
        "op_prefix": op_prefix,
    })
