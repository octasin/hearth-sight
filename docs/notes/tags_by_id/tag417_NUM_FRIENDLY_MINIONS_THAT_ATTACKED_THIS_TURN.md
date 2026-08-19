# NUM_FRIENDLY_MINIONS_THAT_ATTACKED_THIS_TURN (417)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 追踪本回合内已执行攻击的友方随从数量。是一个回合级计数器。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1245）
```csharp
NUM_FRIENDLY_MINIONS_THAT_ATTACKED_THIS_TURN = 417,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_RESOURCES_SPENT_THIS_GAME | 418 | 枚举相邻，同为计数器型 tag |
