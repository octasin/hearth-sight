# PROTECTED (35)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称语义和与 PROTECTING(34) 的配对关系推断：标记被保护的实体——即因嘲讽（Taunt）随从在场而不可被直接攻击的目标。当敌方场上存在嘲讽随从时，推测服务端将嘲讽随从标记为 PROTECTING，将其余可攻击目标标记为 PROTECTED。

此 tag 推测是纯运行时状态，由服务端在攻击目标选择阶段根据战场嘲讽随从状态动态设置和清除。客户端代码中无 HasTag/GetTag/SetTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：601）
```csharp
PROTECTED = 35,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROTECTING | 34 | 成对——PROTECTING 标记阻挡者（嘲讽随从），PROTECTED 标记被保护者 |
| DEFENDING | 36 | 同属战斗状态 tag 组——DEFENDING 标记被指定为攻击目标的实体 |
| ATTACKING | 38 | 同属战斗状态 tag 组——ATTACKING 标记发起攻击的实体 |
