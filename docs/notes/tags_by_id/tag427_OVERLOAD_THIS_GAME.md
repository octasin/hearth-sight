# OVERLOAD_THIS_GAME (427)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 追踪整局游戏中玩家累计的过载（Overload）总量。过载是萨满祭司的职业机制。是一个游戏级计数器。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：259）
```csharp
OVERLOAD_THIS_GAME = 427,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERLOAD | 215 | 过载机制的基础 tag，427 追踪此机制的累计总量 |
