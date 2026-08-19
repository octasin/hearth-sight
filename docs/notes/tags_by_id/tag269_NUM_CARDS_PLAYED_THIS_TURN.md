# NUM_CARDS_PLAYED_THIS_TURN (269)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 为计数器类型的 tag，挂载在玩家实体上，记录当前回合已打出的卡牌数量。推测用于驱动连击（Combo）机制：当此值 >= 1 时 COMBO_ACTIVE (266) 被激活，连击卡牌的额外效果才能触发。也可能被其他"本回合每打出 X 张卡牌"类效果引用。每个己方回合开始时重置为 0。客户端代码不可得，读写由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：939）
```csharp
NUM_CARDS_PLAYED_THIS_TURN = 269,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COMBO_ACTIVE | 266 | 直接关联——NUM_CARDS_PLAYED_THIS_TURN >= 1 时 COMBO_ACTIVE 被设置 |

无其他明确关联 tag。
