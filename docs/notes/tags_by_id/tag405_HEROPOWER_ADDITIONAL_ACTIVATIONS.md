# HEROPOWER_ADDITIONAL_ACTIVATIONS (405)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 可能控制"英雄技能每回合额外可用次数"。

推测用法：某些卡牌效果允许英雄技能一回合使用多次（如"本回合你的英雄技能可以额外使用一次"），服务端通过设置此 tag 的值来控制额外可用次数。从名称中的复数"ACTIVATIONS"推测，此 tag 的值可能为数值型（表示额外可用次数），而非简单的布尔开关。

此 tag 在客户端 C# 代码中无任何 HasTag/GetTag/SetTag 调用，仅存在于枚举定义中。值的写入和读取逻辑推测完全由服务端控制，客户端如何获取此信息并更新按钮状态的具体机制未在客户端代码中暴露。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：139）
```csharp
HEROPOWER_ADDITIONAL_ACTIVATIONS = 405,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_TIMES_HERO_POWER_USED_THIS_GAME | 394 | 同一英雄技能系统，控制使用次数计数 |
