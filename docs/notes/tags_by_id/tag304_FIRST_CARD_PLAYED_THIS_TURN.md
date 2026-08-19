# FIRST_CARD_PLAYED_THIS_TURN (304)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，FIRST_CARD_PLAYED_THIS_TURN 可能标记当前回合打出的第一张卡牌。名称拆解："FIRST"= 第一张、"CARD"= 卡牌、"PLAYED"= 已打出、"THIS_TURN"= 本回合。推测属于服务端内部标记，可能用于实现"如果你是本回合打出的第一张牌"这类条件效果——但具体使用场景和设置逻辑均无法从客户端代码验证。

客户端代码中未找到此 tag 的消费逻辑，CARD_TAG.json 中无记录，dbf 中也无记录。无法确认此 tag 是否在实际游戏中被使用——可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：987）
```csharp
FIRST_CARD_PLAYED_THIS_TURN,
```
枚举值隐式递增自 `MAGNET = 303`，因此 `FIRST_CARD_PLAYED_THIS_TURN = 304`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_CARDS_PLAYED_THIS_TURN | — | 推测：名称语义相关——一个标记是否为第一张（布尔），一个记录本回合打出数量（计数）。纯名称推断，无代码或数据证据 |

注意：该关联完全是推测，无代码或数据证据支撑。
