# AVENGE (2129)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 121 records (CARD_TAG 120 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 120 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

AVENGE（"复仇"）是炉石战场（Battlegrounds）模式的关键词机制。具有 AVENGE 的随从在友方随从死亡时触发奖励效果（如 buff、召唤等）。AVENGE(X) 中的 X 表示需要友方随从死亡多少次后才触发（如 AVENGE(3) 表示每 3 个友方随从死亡触发一次）。

### 值的来源

全部来自 dbf CARD_TAG 静态配置（120 张卡牌，全部 value=1）。所有 120 条记录均为 isPowerKeywordTag（100%），无一为 isReferenceTag——AVENGE 始终作为卡牌自身关键词出现，不通过引用传递。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_AVENGE`，备注为 "Avenge (X)"，表明这是一个带参数的关键词。

### 生命周期

卡牌设计时在 CARD_TAG 中静态配置。对局中友方随从死亡时，服务端检查战场上拥有 AVENGE 的随从，累计计数并在达到阈值时触发奖励效果。客户端通过 EntityBase.HasAvenge() 和 Card.cs 的 tag 变更处理器读取此 tag。复仇计数的累积和奖励触发逻辑均由服务端控制（客户端代码中未暴露）。

## 代码引用

### EntityBase.cs — `HasAvenge()`（行：182）

```csharp
public bool HasAvenge()
{
    return this.HasTag(GAME_TAG.AVENGE);
}
```

实体属性便捷查询方法。用 HasTag 检查 AVENGE 是否为真。

### Card.cs — tag 变更处理器（行：3199）

```csharp
if (tag == GAME_TAG.AVENGE)
{
    goto IL_817;
}
```

在 Card 的 tag 变更处理逻辑中，当 AVENGE tag 发生变化时跳转到标签 IL_817 处的处理代码块。该处理块的具体逻辑需要查看 IL_817 处的反编译代码——从上下文看 AVENGE 被放在与 DECK_ACTION_COST 和 LOCATION_ACTION_COOLDOWN 同级的 tag 分支中，属于需要触发 UI 或视觉更新的 tag 变更类型。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FRENZY | 1637 | 机制相似——均是在特定条件（友方死亡 vs 自身受伤）下触发奖励的关键词 |
| HONORABLE_KILL | 1920 | EntityBase.cs 中同一批关键词便捷方法的相邻定义 |
| COUNTER | 340 | EntityBase.cs 中同一批关键词便捷方法——HasCounter() 在 HasHonorableKill() 之后 |

## 值语义

**类型**：布尔（带参数变体 AVENGE(X)，参数由其他 tag 或卡牌文本控制）

| 值 | 含义 |
|----|------|
| 0 | 无复仇能力 |
| 1 | 具有复仇——友方随从死亡时累计计数并触发奖励效果 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 120 | 全部 value=1（布尔型关键词）；120 条全部为 isPowerKeywordTag（100%），0 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_AVENGE`，本地化文本键 `GLOBAL_KEYWORD_AVENGE_TEXT`，备注 "Avenge (X)" |
