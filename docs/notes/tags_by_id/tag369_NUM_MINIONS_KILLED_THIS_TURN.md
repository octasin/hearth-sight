# NUM_MINIONS_KILLED_THIS_TURN (369)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 追踪本回合内被消灭的随从总数（不分敌我）。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1153）
```csharp
NUM_MINIONS_KILLED_THIS_TURN,
```

## 关联 tag

无明确关联 tag。
