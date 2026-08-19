# NUM_FRIENDLY_MINIONS_THAT_DIED_THIS_TURN (398)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 追踪本回合内友方随从的死亡次数。是一个回合级计数器。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1205）
```csharp
NUM_FRIENDLY_MINIONS_THAT_DIED_THIS_TURN = 398,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_FRIENDLY_MINIONS_THAT_DIED_THIS_GAME | 412 | 游戏级对应 tag，398 追踪回合级，412 追踪整局游戏 |
| NUM_CARDS_DRAWN_THIS_TURN | 399 | 枚举相邻，同为回合级计数器 |
