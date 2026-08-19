# SHRINE (1057)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 38 条记录 (CARD_TAG, KEYWORD_TEXT) | `_query_card_tag.py` → 37 cards

## 机制

从名称和 dbf 数据推断：SHRINE（神龛）是一种特殊卡牌类型标记。所有 37 张携带此 tag 的卡牌 tagValue 均为 1，其中 9 条为 isReferenceTag（引用 tag）。在 KEYWORD_TEXT 中对应关键词 `GLOBAL_KEYWORD_SHRINE`，tooltip 初始顺序为 84000，说明这是一个在游戏中显示的关键词标记。推测此 tag 标记卡牌为"神龛"类型（如冒险模式中的特殊英雄技能载体）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1393）
```csharp
SHRINE = 1057,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 37 | 全部值为 1，布尔型标记；9 条 isReferenceTag=1 |
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_SHRINE`，文本键 `GLOBAL_KEYWORD_SHRINE_TEXT`，tooltip 顺序 84000 |

**值分布**：`{1: 37}` — 仅布尔型标记，值为 1 表示"是神龛"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 同为特殊载体标记，可能在神龛卡牌中联动（推测） |

无其他明确关联 tag。
