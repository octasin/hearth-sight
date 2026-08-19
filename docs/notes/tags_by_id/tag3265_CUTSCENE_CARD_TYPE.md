# CUTSCENE_CARD_TYPE (3265)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag, SetTag], 4 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 标记实体为**过场动画（Cutscene）中的卡牌**。Cutscene 卡牌是炉石教程、单人冒险等模式中用于演出效果的临时实体——它们模拟卡牌的外观和行为但不参与正常的对局逻辑。

客户端在四个子系统中消费此 tag：

1. **实体创建**（`CutsceneCardLoader`）：创建 cutscene 实体时，调用 `SetTag(CUTSCENE_CARD_TYPE, type)` 将卡牌类型写入此 tag。这是 tag 的**写入方**，在客户端代码中可见。
2. **身份查询**（`EntityBase.IsCutsceneEntity()`）：`HasTag(CUTSCENE_CARD_TYPE)` 供其他模块判断实体是否为 cutscene 卡牌。
3. **伤害动画跳过**（`Card`）：如果实体在 PLAY zone 之外但属于 cutscene，仍然允许播放伤害动画——这是正常卡牌不会触发的路径。
4. **攻击动画特殊处理**（`AttackSpellController`）：cutscene 卡牌攻击时跳过 `FINISH_ATTACK_SPELL_ON_DAMAGE` 检查，直接返回需要完成攻击 spell。

### 值的来源

值由客户端代码写入（`CutsceneCardLoader` 创建 cutscene 实体时 SetTag），将卡牌类型（TAG_CARDTYPE）存入此 tag。dbf 中无静态配置——纯运行时动态设置。

### 生命周期

Cutscene 实体创建时写入，实体销毁时清除。仅用于过场动画期间的临时实体。

## 代码引用

### CutsceneCardLoader.cs — 写入方（行：288-295）

```csharp
foreach (CardTagDbfRecord cardTagDbfRecord in list)
{
    entity.SetTag(cardTagDbfRecord.TagId, cardTagDbfRecord.TagValue);
}
entity.SetTag<TAG_CARDTYPE>(GAME_TAG.CARDTYPE, type);
entity.SetTag<TAG_CARDTYPE>(GAME_TAG.CUTSCENE_CARD_TYPE, type);
entity.SetTag<TAG_ZONE>(GAME_TAG.ZONE, zone);
```

创建 cutscene 实体时，在设置 `CARDTYPE` 之后同步设置 `CUTSCENE_CARD_TYPE` 为同一类型值。这是客户端可见的写入方。

### EntityBase.cs — `IsCutsceneEntity()`（行：470-473）

```csharp
public bool IsCutsceneEntity()
{
    return this.HasTag(GAME_TAG.CUTSCENE_CARD_TYPE);
}
```

供外部模块查询实体是否为 cutscene 卡牌的便捷方法。

### Card.cs — 伤害动画条件放宽（行：2858）

```csharp
if (this.m_entity.GetZone() != TAG_ZONE.PLAY && !this.m_entity.HasTag(GAME_TAG.CUTSCENE_CARD_TYPE))
{
    return;
}
Spell actorSpell = this.GetActorSpell(SpellType.DAMAGE, true);
```

如果实体不在 PLAY zone 且不是 cutscene 卡牌，跳过伤害动画。Cutscene 卡牌豁免此限制——即使不在 PLAY zone 也可播放伤害动画。

### AttackSpellController.cs — 攻击动画（行：280-283）

```csharp
if (entity.HasTag(GAME_TAG.CUTSCENE_CARD_TYPE))
{
    return true;
}
```

Cutscene 卡牌攻击时直接返回 true（需要完成攻击 spell），跳过后面的 `FINISH_ATTACK_SPELL_ON_DAMAGE` 检查。

### GAME_TAG.cs — 枚举定义（行：2025）

```csharp
CUTSCENE_CARD_TYPE = 3265,
```

## 关联 tag

无明确的关联 tag。此 tag 是 cutscene 系统的独立标记。

## 值语义

**类型**：数值（TAG_CARDTYPE 枚举值）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 cutscene 实体（正常卡牌/随从） |
| >0 | Cutscene 实体的卡牌类型（与 CARDTYPE 相同） |
