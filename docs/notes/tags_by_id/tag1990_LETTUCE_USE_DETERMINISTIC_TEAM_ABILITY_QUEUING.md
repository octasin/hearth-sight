# LETTUCE_USE_DETERMINISTIC_TEAM_ABILITY_QUEUING (1990)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断，此 tag 控制佣兵（Lettuce/Mercenaries）模式中的技能队列行为。"DETERMINISTIC_TEAM_ABILITY_QUEUING" 推测指是否使用确定性（可预测的/固定顺序）的队伍技能排队机制——而非随机或其他顺序。可能是一个模式开关或规则标记。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义

```csharp
LETTUCE_USE_DETERMINISTIC_TEAM_ABILITY_QUEUING = 1990,
```

## 关联 tag

无明确关联 tag。"LETTUCE_" 前缀表明属于佣兵模式子系统，但枚举上下文中无其他直接功能关联的 tag。
