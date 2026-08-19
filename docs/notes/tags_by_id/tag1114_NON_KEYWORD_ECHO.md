# NON_KEYWORD_ECHO (1114)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 5 条记录 (CARD_TAG) | `_query_card_tag.py` → 5 cards

## 机制

从名称和 dbf 数据推断：NON_KEYWORD_ECHO（非关键词回响）标记那些具有"回响"机制效果但不显示"回响"关键词的卡牌。5 张卡牌的 CARD_TAG 值均为 1（布尔型标记），且全部 5 条记录的 isPowerKeywordTag = 1——说明此 tag 与 power 关键词系统关联，但被标记为"非关键词"（不在卡牌上显示关键词 UI）。推测这些卡牌在效果上等价于回响（同一回合可多次使用），但出于设计原因不作为正式关键词展示。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1437）
```csharp
NON_KEYWORD_ECHO = 1114,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 5 | 全部值为 1（布尔型标记）；isPowerKeywordTag 全为 1 |

**值分布**：`{1: 5}` — 纯布尔型标记。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ECHO | - | 推测为回响的核心机制 tag，NON_KEYWORD_ECHO 是非关键词变体（推测） |

无其他明确关联 tag（未在 index 中找到 ECHO tag 的精确 ID）。
