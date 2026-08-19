# NUM_MINIONS_PLAYED_THIS_TURN (317)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

> **三无 tag**：无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：NUM_MINIONS_PLAYED_THIS_TURN（本回合使用的随从数量）推测为挂载在玩家实体上的回合计数器，追踪当前玩家在本回合中打出的随从牌数量。推测每个己方回合开始时重置为 0，每打出一张随从牌时递增。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：995）
```csharp
NUM_MINIONS_PLAYED_THIS_TURN,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_CARDS_PLAYED_THIS_TURN | 269 | 同模式——本回合使用卡牌总数（含法术、武器等），NUM_MINIONS_PLAYED_THIS_TURN 是其随从子集 |

## 值语义

**类型**：数字（计数器）

| 值 | 含义 |
|----|------|
| 0 | 本回合尚未使用随从（推测每回合重置） |
| N (>0) | 本回合已使用 N 个随从 |
