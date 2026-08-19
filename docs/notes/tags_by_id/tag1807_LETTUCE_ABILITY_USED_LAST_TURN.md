# LETTUCE_ABILITY_USED_LAST_TURN (1807)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断，此 tag 标记佣兵（Lettuce/Mercenaries）模式中上一回合是否使用了技能。推测是一个布尔标记，由服务端在每回合结束时根据是否有技能被使用而更新。可能用于判定某些与技能使用历史相关的效果触发条件。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2063）

```csharp
LETTUCE_ABILITY_USED_LAST_TURN = 1807,
```

## 关联 tag

无明确关联 tag。"LETTUCE_" 前缀表明属于佣兵模式子系统。
