# BURNING (392)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 记录玩家回合结束时未使用的（"燃烧"的）法力水晶数量。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1195）
```csharp
BURNING = 392,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERLOAD_LOCKED | 393 | 枚举相邻，同为法力水晶相关机制 |
