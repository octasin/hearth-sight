# NUM_MINIONS_PLAYER_KILLED_THIS_TURN (368)

> **Tier 2** 🔴 纯服务端 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

> **三无 tag**：无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：NUM_MINIONS_PLAYER_KILLED_THIS_TURN（本回合玩家消灭的随从数量）推测为挂载在玩家实体上的回合计数器，追踪当前玩家在本回合中主动消灭的敌方随从数量。与 NUM_MINIONS_KILLED_THIS_TURN (369) 的区别推测为：368 仅统计玩家主动消灭的随从，369 统计所有随从死亡。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1151）
```csharp
NUM_MINIONS_PLAYER_KILLED_THIS_TURN,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_MINIONS_KILLED_THIS_TURN | 369 | 同族计数器——推测 369 统计所有随从死亡（不分敌我），368 仅统计玩家主动消灭；ID 相邻，枚举位置相邻 |
