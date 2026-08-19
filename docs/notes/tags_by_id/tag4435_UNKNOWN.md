# UNKNOWN_4435 (4435)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG) | `_query_card_tag.py` → 2 cards
> 🔴 纯服务端

## 机制

此 tag 不在 `GAME_TAG.cs` 枚举中——客户端代码完全没有引用。从名称无法推断含义（名称为 UNKNOWN，dbf 中无对应的名称映射）。

2 张卡牌在 `CARD_TAG` 中静态携带此 tag，值均为 1：
- cardId 48757 (BOT_434)：随从卡，"While in your hand, this is a 3/4 copy of the last minion you played."
- cardId 118481 (DINO_407)：随从卡，"While in your hand, this is a 3/4 copy of the last minion your opponent played."

两张卡牌的效果相似——都是手牌中变形为上一个打出的随从的 3/4 复制。推测此 tag 可能是一个服务端标记，用于标识"手牌复制型"变形随从的行为逻辑，但具体机制客户端不可得。

## 代码引用

### 无 GAME_TAG.cs 定义

此 tag ID 4435 在 `GAME_TAG.cs` 中不存在对应枚举条目。相邻 tag：
- 4423: `BACON_HERO_QUEST_REWARD_SDN1`
- 4439: `HERO_CANT_BE_DESTROYED`

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | cardId 48757, 118481；值均为 1；isReferenceTag=0 |

## 关联 tag

无明确关联 tag。
