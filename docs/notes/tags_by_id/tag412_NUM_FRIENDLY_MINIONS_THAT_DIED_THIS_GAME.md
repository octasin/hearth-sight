# NUM_FRIENDLY_MINIONS_THAT_DIED_THIS_GAME (412)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 追踪整局游戏中友方随从的累计死亡次数。是一个游戏级计数器（与回合级 `NUM_FRIENDLY_MINIONS_THAT_DIED_THIS_TURN`（398）对应）。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1227）
```csharp
NUM_FRIENDLY_MINIONS_THAT_DIED_THIS_GAME = 412,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_FRIENDLY_MINIONS_THAT_DIED_THIS_TURN | 398 | 回合级对应 tag。412 追踪游戏级，398 追踪回合级 |
