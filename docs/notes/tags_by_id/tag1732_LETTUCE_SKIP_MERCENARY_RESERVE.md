# LETTUCE_SKIP_MERCENARY_RESERVE (1732)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> **三无 tag** — 无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：此 tag 标记佣兵战纪（Lettuce/Mercenaries）模式中跳过"佣兵后备"机制——推测用于某些特殊条件下（如特定装备或宝藏效果），使实体绕过正常的佣兵后备替换流程。与关联 tag LETTUCE_MERCENARY_RESERVE (1731) 成对出现。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1406）
```csharp
LETTUCE_SKIP_MERCENARY_RESERVE = 1732,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_MERCENARY_RESERVE | 1731 | 从名称推断——SKIP_MERCENARY_RESERVE 与 MERCENARY_RESERVE 语义互斥（跳过 vs 执行后备），编号相邻（1731/1732） |
