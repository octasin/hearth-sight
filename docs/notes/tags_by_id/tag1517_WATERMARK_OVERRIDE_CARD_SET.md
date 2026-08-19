# WATERMARK_OVERRIDE_CARD_SET (1517)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 2 files, 8 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 覆写卡牌的水印扩展包标记。炉石卡牌左下角通常显示其所属扩展包的水印图标（如"贫瘠之地的锤炼"标志），但某些卡牌需要显示不同的扩展包水印（例如衍生卡、Token 卡、或预变身后的原始卡牌在历史记录中应显示原始扩展包而非生成者的扩展包）。此 tag 的值是一个 `TAG_CARD_SET` 枚举值，直接指定水印应显示的扩展包。

**读取侧**（Entity.cs）：`GetWatermarkCardSetOverride()` 从实体运行时值和 EntityDef 静态定义两个路径读取该 tag。优先从实体读取（`HasTag` + `GetTag`），若实体未设则回退到 EntityDef。返回值为 `TAG_CARD_SET` 枚举，用于驱动 UI 层的水印渲染。该方法是实体上的一个公共方法，被外部 UI 系统调用以获取当前实体的水印扩展包。

**写入侧**（HistoryManager.cs）：历史管理器在创建历史记录中的"假实体"（fake entity）时，通过 `SetTag` 将该 tag 写入这些临时实体。涉及四个假实体创建方法，覆盖不同的游戏场景：

1. `CreatePreTransformedEntity()`（行 85）— 预变身实体：展示随从被变形前的原始形态时，原始卡牌的水印应显示其本身的扩展包。
2. `CreateFakeEntity()`（行 105）— 通用假实体：用于历史记录中显示衍生卡/Token 卡时，传递原始实体的水印覆写。
3. `CreateFakeHiddenEntity()`（行 147）— 隐藏假实体：信息不可见的实体，仍需要正确的水印。
4. `CreateSecretDeathrattleEntity()`（行 176）— 奥秘/亡语生成的实体：在历史记录中展示触发效果生成的卡牌时。

所有四个写入点都通过 `entity.GetWatermarkCardSetOverride()` 获取原始实体的水印覆写值，然后通过 `SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET, ...)` 写入新建的假实体。

**值的来源**：dbf 无 CARD_TAG 记录，但 `GetWatermarkCardSetOverride()` 有 EntityDef 回退路径——EntityDef 中的值来自卡牌数据定义（可能不同于 CARD_TAG 表），此路径为卡牌设计时预配置的水印覆写。运行时实体上的值有两方面来源：(1) 服务端可能在实体创建时设置此 tag，反映该实体的正确扩展包水印；(2) 历史管理器在创建假实体时从原始实体复制此值。

**生命周期**：客户端侧的生命周期是明确的——`GetWatermarkCardSetOverride()` 在需要渲染水印时被调用（按需读取）；`SetTag` 仅在历史管理器创建假实体时被调用（历史记录构建期间）。实体自身的 tag 值推测由服务端设置后在对局中保持不变。假实体上的值因假实体的临时性质，推测在历史记录展示完毕后随假实体一起销毁。

**与 HIDE_WATERMARK 的关系**：HIDE_WATERMARK (1107) 控制是否显示水印，此 tag 控制显示哪个水印。两者的交互逻辑（同时存在时的优先级）客户端代码未暴露。

## 代码引用

### Entity.cs — `GetWatermarkCardSetOverride()`（行：3667-3679）

```csharp
public TAG_CARD_SET GetWatermarkCardSetOverride()
{
    if (base.HasTag(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET))
    {
        return (TAG_CARD_SET)base.GetTag(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET);
    }
    EntityDef entityDef = this.GetEntityDef();
    if (entityDef != null && entityDef.HasTag(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET))
    {
        return (TAG_CARD_SET)entityDef.GetTag(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET);
    }
    return TAG_CARD_SET.INVALID;
}
```

读取逻辑：实体运行时值优先 → EntityDef 静态定义回退 → 无则返回 INVALID。这是水印覆写的唯一读取入口，被 UI 和历史管理器调用。

### HistoryManager.cs — `CreatePreTransformedEntity()`（行：65-86）

```csharp
private global::Entity CreatePreTransformedEntity(global::Entity entity)
{
    int tag = entity.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD);
    if (tag == 0)
    {
        return null;
    }
    string text = GameUtils.TranslateDbIdToCardId(tag, false);
    if (string.IsNullOrEmpty(text))
    {
        return null;
    }
    global::Entity entity2 = new global::Entity();
    EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
    entity2.InitCard();
    entity2.ReplaceTags(entityDef.GetTags());
    entity2.LoadCard(text, null, false);
    entity2.SetTag(GAME_TAG.CONTROLLER, entity.GetControllerId());
    entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
    entity2.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, entity.GetPremiumType());
    entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET, entity.GetWatermarkCardSetOverride());
    return entity2;
}
```

写入点 1：预变身实体的历史记录展示。`TRANSFORMED_FROM_CARD` 记录原始卡牌 ID，创建假实体时将其水印覆写设为原始卡牌的扩展包。

### HistoryManager.cs — `CreateFakeEntity()`（行：90-111）

```csharp
private global::Entity CreateFakeEntity(global::Entity entity)
{
    string cardId = entity.GetCardId();
    if (string.IsNullOrEmpty(cardId))
    {
        return null;
    }
    global::Entity entity2 = new global::Entity();
    EntityDef entityDef = DefLoader.Get().GetEntityDef(cardId);
    entity2.InitCard();
    entity2.ReplaceTags(entityDef.GetTags());
    entity2.LoadCard(cardId, null, false);
    entity2.SetTag(GAME_TAG.CONTROLLER, entity.GetControllerId());
    entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
    entity2.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, entity.GetPremiumType());
    entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET, entity.GetWatermarkCardSetOverride());
    if (cardId == "TTN_724t")
    {
        entity2.SetTag(GAME_TAG.COST, entity.GetDefCost());
    }
    return entity2;
}
```

写入点 2：通用假实体。用于历史记录中的衍生/Token 卡牌展示。特殊处理 `TTN_724t` 的费用。

### HistoryManager.cs — `CreateFakeHiddenEntity()`（行：135-154）

```csharp
private global::Entity CreateFakeHiddenEntity()
{
    ...
    EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
    ...
    entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET, entity.GetWatermarkCardSetOverride());
    if (text == "TTN_724t")
    {
        int tagValue = Mathf.Max(entity.GetDefCost() - 2, 0);
        entity2.SetTag(GAME_TAG.COST, tagValue);
    }
    return entity2;
}
```

写入点 3：隐藏假实体。对不可见信息实体同样传递水印覆写。

### HistoryManager.cs — `CreateSecretDeathrattleEntity()`（行：157-178）

```csharp
private global::Entity CreateSecretDeathrattleEntity(global::Entity entity)
{
    if (!entity.HasSecretDeathrattle())
    {
        return null;
    }
    string text = "GIL_222t";
    ...
    entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET, entity.GetWatermarkCardSetOverride());
    return entity2;
}
```

写入点 4：奥秘/亡语的 Token 实体。固定使用卡牌 ID `GIL_222t`（女巫森林的奥秘 Token），但水印覆写来自原始实体。

### GAME_TAG.cs — 枚举定义（行：695）

```csharp
WATERMARK_OVERRIDE_CARD_SET = 1517,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_WATERMARK | 1107 | 同属水印系统的 tag——HIDE_WATERMARK 控制是否显示水印，WATERMARK_OVERRIDE_CARD_SET 控制显示哪个扩展包的水印。两者在 GAME_TAG.cs 中相邻定义 |

## 值语义

**类型**：枚举（`TAG_CARD_SET`）

| 值 | 含义 |
|----|------|
| INVALID（默认） | 未覆写，使用卡牌原始扩展包水印 |
| 具体 CARD_SET 值 | 强制显示指定扩展包的水印图标 |

dbf 无记录——纯运行时 tag。值由服务端在实体创建时设定，历史管理器创建假实体时从原始实体复制。假实体上的值随假实体销毁而清除。
