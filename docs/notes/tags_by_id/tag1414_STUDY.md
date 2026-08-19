# STUDY (1414)

> **Tier 2** 🔴 纯服务端 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT 1)

## 机制

dbf 中 KEYWORD_TEXT 记录了 STUDY 关键词文本（m_name=GLOBAL_KEYWORD_STUDY，m_tooltipInitOrder=87000）。从名称推断，"Study"（研习）可能是一个关键词或机制——推测与"研习法术"或"法术学习"相关（如在手牌中时发现一张法术牌，或降低特定类型卡牌的费用）。

CARD_TAG 中无记录——此 tag 不在任何卡牌的静态配置中，仅作为 KEYWORD_TEXT 引用键注册了关键词文本。

写入由服务端控制，客户端无代码引用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1605）
```csharp
STUDY = 1414,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | m_name=GLOBAL_KEYWORD_STUDY, m_tooltipInitOrder=87000 |

## 关联 tag

无明确关联 tag。
