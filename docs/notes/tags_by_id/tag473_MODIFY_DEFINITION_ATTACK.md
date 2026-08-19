# MODIFY_DEFINITION_ATTACK (473)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 用于"修改定义的攻击力"（Modify Definition Attack）。在炉石中，随从的攻击力可能有多种来源：基础攻击力（ATK tag）、buff/debuff、光环（aura）、以及"设为特定值"的效果（如"将一个随从的攻击力变为 1"）。推测 MODIFY_DEFINITION_ATTACK 与 SET_ATK 或基础攻击力修改有关——用于区分"修改原始攻击力定义"与"施加临时 buff"两种不同的攻击力变化路径。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1297）

```csharp
// Token: 0x04010C03 RID: 68611
MODIFY_DEFINITION_ATTACK = 473,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MODIFY_DEFINITION_HEALTH | 474 | 命名模式对称——同系列 tag，成对出现用于同时修改攻击力与生命值的定义值 |
