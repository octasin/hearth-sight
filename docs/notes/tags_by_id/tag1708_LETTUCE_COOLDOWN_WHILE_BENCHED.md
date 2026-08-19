# LETTUCE_COOLDOWN_WHILE_BENCHED (1708)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> **三无 tag** — 无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：此 tag 标记佣兵战纪（Lettuce/Mercenaries）模式中一个佣兵在替补席（benched）期间是否仍能冷却技能。推测替补佣兵拥有此标记时，其技能冷却时间在替补期间正常推进。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1383）
```csharp
LETTUCE_COOLDOWN_WHILE_BENCHED = 1708,
```

## 关联 tag

无明确关联 tag。
