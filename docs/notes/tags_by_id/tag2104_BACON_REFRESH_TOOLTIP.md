# BACON_REFRESH_TOOLTIP (2104)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 128 条记录 (CARD_TAG 127 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 127 cards

## 机制

从名称推断：此 tag 是酒馆战棋（Battlegrounds）中"刷新"关键词的工具提示标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Refresh"，`m_name` 为 `GLOBAL_KEYWORD_REFRESH`，确认其对应游戏内的"刷新"关键词。

CARD_TAG 中全部 127 条记录均为 `isReferenceTag: 1`、值为 1，表明这是一个布尔型引用 tag——卡牌通过设置此 tag 来声明自己拥有"刷新"关键词，客户端据此显示对应的关键词工具提示。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1717）
```csharp
BACON_REFRESH_TOOLTIP = 2104,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 127 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_REFRESH` — 关键词文本键名，tooltipInitOrder: 94000 |

## 关联 tag

无明确关联 tag。
