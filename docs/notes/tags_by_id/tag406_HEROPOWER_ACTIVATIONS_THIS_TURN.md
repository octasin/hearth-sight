# HEROPOWER_ACTIVATIONS_THIS_TURN (406)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 可能记录"本回合英雄技能已使用的次数"（与 tag 394 NUM_TIMES_HERO_POWER_USED_THIS_GAME 的区别在于，本 tag 限定在本回合范围内，而 394 是整个对局的累计计数）。

推测用法：某些卡牌效果依赖本回合英雄技能是否已被使用（如"如果你本回合还未使用过英雄技能..."），服务端在每次英雄技能激活后递增此计数，每回合开始时重置。

此 tag 在客户端 C# 代码中无任何 HasTag/GetTag/SetTag 调用，仅存在于枚举定义中。值的写入、读取和回合重置逻辑推测完全由服务端维护，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：141）
```csharp
HEROPOWER_ACTIVATIONS_THIS_TURN,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_TIMES_HERO_POWER_USED_THIS_GAME | 394 | 同一英雄技能系统——394 为全局限计数，本 tag 为回合内计数 |
| HEROPOWER_ADDITIONAL_ACTIVATIONS | 405 | 同一英雄技能系统，控制额外可用次数 |
