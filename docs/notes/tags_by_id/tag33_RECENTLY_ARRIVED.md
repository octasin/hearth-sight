# RECENTLY_ARRIVED (33)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：标记一个实体"刚刚到达"战场——即本回合才被召唤/进入 PLAY 的随从。用于控制冲锋（Charge）类效果（通常仅召唤回合可攻击）和召唤失调（summoning sickness）机制。

客户端代码中无 HasTag/GetTag/SetTag 调用——此状态由服务端管理。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：605）
```csharp
RECENTLY_ARRIVED = 33,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROTECTING | 34 | ID 紧邻，同属战斗状态 tag 组（33-38 区域） |
| PROTECTED | 35 | 同属战斗状态 tag 组 |
| DEFENDING | 36 | 同属战斗状态 tag 组 |
| ATTACKING | 38 | 同属战斗状态 tag 组——RECENTLY_ARRIVED 控制能否攻击，ATTACKING 标记正在攻击 |
