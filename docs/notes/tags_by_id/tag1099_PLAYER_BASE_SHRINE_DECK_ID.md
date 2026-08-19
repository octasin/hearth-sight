# PLAYER_BASE_SHRINE_DECK_ID (1099)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 27 条记录 (CARD_TAG) | `_query_card_tag.py` → 27 cards

## 机制

从名称推断：PLAYER_BASE_SHRINE_DECK_ID 标记玩家基础神龛套牌的 ID。27 张卡牌携带此 tag，值分布在 2041-2069 范围内（27 个不同值，每张卡牌一个唯一值），推测每个值指向一个不同的神龛套牌 ID。此 tag 出现在与 SHRINE（tag 1057）相同的卡牌群中（同一批 cardId：50772-52993），推测 SHRINE 标记卡牌为神龛类型，而 PLAYER_BASE_SHRINE_DECK_ID 记录该神龛对应的基础套牌编号。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1555）
```csharp
PLAYER_BASE_SHRINE_DECK_ID = 1099,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 27 | 每张卡牌一个唯一值，范围 2041-2069；isReferenceTag 全为 0 |

**值分布**：27 个不同值，各出现 1 次——每个值对应一个特定套牌 ID。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHRINE | 1057 | 同一批卡牌（神龛）携带，SHRINE 标记类型，本 tag 记录套牌 ID |

无其他明确关联 tag。
