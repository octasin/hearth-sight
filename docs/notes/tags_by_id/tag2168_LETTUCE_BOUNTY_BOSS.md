# LETTUCE_BOUNTY_BOSS (2168)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 41 条记录 (CARD_TAG.json) | `_query_card_tag.py` -> 41 cards

## 机制

dbf 数据：41 张卡牌的 CARD_TAG 中 LETTUCE_BOUNTY_BOSS = 1，无 isReferenceTag 或 isPowerKeywordTag 记录。所有记录的值均为 1，推测此 tag 为布尔标记。

从名称推断：此 tag 标记炉石佣兵战纪（Lettuce/Mercenaries）模式中的悬赏首领（Bounty Boss）。标记为 Bounty Boss 的卡牌在佣兵 PvE 战斗中作为关底首领出现。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：2083）
```csharp
LETTUCE_BOUNTY_BOSS = 2168,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 41 | 全部值为 1；0 isReferenceTag；0 isPowerKeywordTag |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_IS_TREASURE_CARD | 2170 | 相邻枚举值，同为佣兵模式标记 tag |
| LETTUCE_CURRENT_BOUNTY_ID | 2120 | Bounty（悬赏）相关，同属佣兵系统，推断为当前悬赏副本 ID |
| LETTUCE_PASSIVE_ABILITY | 1671 | 同属佣兵模式标记 tag |
