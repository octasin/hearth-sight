# ENRAGE_TOOLTIP (1954)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 7 条记录 (CARD_TAG 6 + KEYWORD_TEXT 1) | `_query_card_tag.py` -> 6 cards

## 机制

从名称和 dbf 数据推断，此 tag 是激怒（Enrage）关键词的 tooltip 标记。dbf 中有 6 条 CARD_TAG 记录（全部值 = 1，isReferenceTag），表明有 6 张卡牌标记为显示激怒 tooltip。另有一条 KEYWORD_TEXT 记录提供关键词文本键名 "GLOBAL_KEYWORD_ENRAGED_TOOLTIP"。

从名称推断，与传统的 ENRAGED 状态不同，这是一个 tooltip 显示标签——用于在卡牌上展示"激怒"关键词的描述文本。客户端代码不可得，tooltip 显示由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义

```csharp
ENRAGE_TOOLTIP = 1954,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 6 | 全部值 = 1, 全部 isReferenceTag；分布在 6 张卡牌上 |
| KEYWORD_TEXT | 1 | m_name = "GLOBAL_KEYWORD_ENRAGED_TOOLTIP"，m_noteDesc = "Enrage" |

KEYWORD_TEXT 中的关键词名称为 `GLOBAL_KEYWORD_ENRAGED_TOOLTIP`，文本键为 `GLOBAL_KEYWORD_ENRAGED_TOOLTIP_TEXT`，tooltip 初始化顺序为 38000。

此 tag 不在任何卡牌的 CARD_TAG 以外的地方出现（例如 SUBSET_RULE 等均为 0），唯一非 CARD_TAG 记录为 KEYWORD_TEXT。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENRAGED | 189 | 推测为激怒状态的核心 tag，ENRAGE_TOOLTIP 是其 tooltip 显示标记 |

## 值语义

**类型**：布尔

从 dbf 数据推断：

| 值 | 含义 |
|----|------|
| 1 | 该卡牌显示激怒 tooltip |

dbf 中 6 条记录全部值为 1，符合 isReferenceTag 模式——仅作为标记存在。
