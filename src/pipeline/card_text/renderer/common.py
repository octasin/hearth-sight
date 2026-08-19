"""card_text_renderer 公共 pipeline —— 所有 builder 共享的最后几步转换。

对应 C# 代码:
  TextUtils.TransformCardTextImpl  → 剥掉 $ / # / a / d 标记（静态卡查无bonus）
  GameStrings.ParseLanguageRules   → |1(韩语助词) / |4(复数)
"""

import re


def strip_bonus_markers(text: str) -> str:
    """去除 $ / # / a / d 标记，保留数值本身。

    C# 里 $N → 法伤加成后的值，#N → 治疗加成，aN → 攻击加成，dN → 护甲加成。
    静态卡查场景无动态 bonus，$3 → 3, #2 → 2, $a1 → 1, $d5 → 5。
    """
    if not text:
        return ""
    return re.sub(r'[$#](?:[ad])?(\d+)', r'\1', text)


def _parse_rule1(text: str) -> str:
    """韩语助词替换。暂取第一个选项，后续完善 batchim 逻辑。"""
    return re.sub(r"\|1\(([^,]+),([^)]+)\)", r"\1", text)


def _parse_rule4(text: str) -> str:
    """复数规则。对应 C# ParseLanguageRule4。简化取第一个选项。"""
    return re.sub(r"\|4\(([^,]+),([^)]+)\)", r"\1", text)


def parse_language_rules(text: str) -> str:
    """语言规则处理。"""
    text = _parse_rule1(text)
    text = _parse_rule4(text)
    return text


def _normalize_newlines(text: str, replacement: str = " ") -> str:
    r"""统一处理换行符。html_text 默认替换为空格，plain_text 直接删除。"""
    text = text.replace("\r\n", replacement)
    text = text.replace("\n", replacement)
    text = text.replace("\r", replacement)
    return text


def common_pipeline(text: str) -> str:
    """所有 builder 最终都走这条公共管道。"""
    text = text.replace("[x]", "")
    text = strip_bonus_markers(text)
    text = parse_language_rules(text)
    return text
