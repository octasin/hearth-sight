# NUM_TIMES_HERO_POWER_USED_THIS_GAME (394)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 可能记录"本局对战中英雄技能已使用的次数"。

推测用法：某些卡牌效果依赖英雄技能使用次数（例如"如果你的英雄技能本局已使用过 3 次"），服务端在每次英雄技能激活后递增此计数，并在需要时读取判断条件是否满足。

此 tag 在客户端 C# 代码中无任何 HasTag/GetTag/SetTag 调用，仅存在于枚举定义中。计数逻辑推测完全由服务端维护，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1199）
```csharp
NUM_TIMES_HERO_POWER_USED_THIS_GAME,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEROPOWER_ADDITIONAL_ACTIVATIONS | 405 | 同一英雄技能系统，控制额外使用次数 |
