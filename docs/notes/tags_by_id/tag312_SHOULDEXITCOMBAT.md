# SHOULDEXITCOMBAT (312)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

> **三无 tag**：无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：SHOULDEXITCOMBAT（应当退出战斗）推测为标记一个实体是否应当离开当前战斗状态。可能用于处理战斗中途需要提前移除实体的场景（如磁力随从分离、随从被移回手牌等）。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：991）
```csharp
SHOULDEXITCOMBAT,
```

## 关联 tag

无明确关联 tag。
