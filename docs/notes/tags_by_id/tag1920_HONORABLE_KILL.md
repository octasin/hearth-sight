# HONORABLE_KILL (1920)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 50 records (CARD_TAG 49 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 49 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

HONORABLE_KILL（"荣誉消灭"）是炉石的关键词机制。具有 HONORABLE_KILL 的卡牌在造成恰好等于目标生命值的伤害并将其消灭时，触发额外奖励效果。例如，一张 3 攻具有荣誉消灭的随从恰好消灭一个 3 血随从时，触发奖励。

### 值的来源

来自 dbf 静态配置（CARD_TAG 中 49 张卡牌，全部 value=1）。其中 41 条为 isPowerKeywordTag（卡牌自身关键词），18 条为 isReferenceTag（通过引用获得）。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_HONORABLEKILL`。此 tag 也可通过附魔（enchantment/aura）赋予实体。

### 生命周期

卡牌设计时在 CARD_TAG 中静态配置。对局中可通过附魔动态赋予。客户端在两个场景读取此 tag：EntityBase.HasHonorableKill() 提供便捷属性查询；Entity.DoEnchantmentsHaveHonorableKill() 遍历实体的所有附魔检查是否任意一个附魔具有 HONORABLE_KILL tag（用于判断该实体能否触发荣誉消灭奖励）。造成伤害是否恰好消灭目标的判断逻辑由服务端控制。

## 代码引用

### EntityBase.cs — `HasHonorableKill()`（行：254）

```csharp
public bool HasHonorableKill()
{
    return this.HasTag(GAME_TAG.HONORABLE_KILL);
}
```

实体属性便捷查询方法。用 HasTag 检查 HONORABLE_KILL 是否为真。

### Entity.cs — `DoEnchantmentsHaveHonorableKill()`（行：2455）

```csharp
public bool DoEnchantmentsHaveHonorableKill()
{
    using (List<global::Entity>.Enumerator enumerator = this.m_attachments.GetEnumerator())
    {
        while (enumerator.MoveNext())
        {
            if (enumerator.Current.HasTag(GAME_TAG.HONORABLE_KILL))
            {
                return true;
            }
        }
    }
    return false;
}
```

遍历实体的所有附魔（attachments），检查是否有任意附魔具有 HONORABLE_KILL tag。这用于判断实体是否通过附魔获得了荣誉消灭能力（而非卡牌自身拥有）。这在荣誉消灭关键词可通过 buff 传播的场景中很重要。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FRENZY | 1637 | EntityBase.cs 中相邻的便捷方法——HasFrenzy() 和 HasHonorableKill() 是同一批关键词查询方法 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无荣誉消灭能力 |
| 1 | 具有荣誉消灭——造成恰好等于目标生命值的伤害并消灭时触发奖励效果 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 49 | 全部 value=1（布尔型关键词）；41 条 isPowerKeywordTag，18 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_HONORABLEKILL`，本地化文本键 `GLOBAL_KEYWORD_HONORABLEKILL_TEXT` |
