# MODIFY_DEFINITION_HEALTH (474)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 用于"修改定义的生命值"（Modify Definition Health）。在炉石中，随从的生命值同样可能有多种来源——基础生命值、buff/debuff、光环、以及"设为特定值"的效果。推测 MODIFY_DEFINITION_HEALTH 与 SET_HEALTH 或基础生命值修改有关——用于区分"修改原始生命值定义"与"施加临时 buff"两种不同的生命值变化路径。

与 MODIFY_DEFINITION_ATTACK（473）成对出现，可能组合使用于"修改原始身材"类效果（如一些中立随从的效果会直接修改定义值而非施加 buff）。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1299）

```csharp
// Token: 0x04010C04 RID: 68612
MODIFY_DEFINITION_HEALTH = 474,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MODIFY_DEFINITION_ATTACK | 473 | 命名模式对称——同系列 tag，成对出现用于同时修改攻击力与生命值的定义值 |
