# OVERRIDECARDTEXTBUILDER (782)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` → 5 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 5 cards
> 🔵 客户端可验证 — GetTag/HasTag 存在

## 机制

OVERRIDECARDTEXTBUILDER 存储一个 `CardTextBuilderType` 枚举值，用于覆盖卡牌的文本构建器（CardTextBuilder）。当 tag 存在且值非零时，系统使用该值对应的 CardTextBuilder 来生成卡牌的描述文本和名称，而非使用卡牌数据库中的默认文本构建器。

客户端在 4 个位置消费此 tag：

1. **构建器选择**：`EntityDef.GetCardTextBuilder()` 优先检查 `HasTag(OVERRIDECARDTEXTBUILDER)`。若存在，用 `GetTag` 的值作为 `CardTextBuilderType` 通过工厂方法创建构建器；否则使用卡牌数据库中的默认类型。

2. **Tag 变化响应（Card 层）**：`Card.OnTagChanged()` 在 tag 变化时清除 EntityDef 中缓存的 CardTextBuilder，强制后续调用重新创建。

3. **Tag 变化响应（Builder 层）**：`CardTextBuilder.OnTagChange()` 当收到此 tag 的变化时，清除 EntityDef 缓存并通过 `actor.UpdatePowersText()` 刷新显示的卡牌文本。

4. **队友观察者**：`TeammateViewer.UpdateCardTextBuilder()` 在更新队友视图中的卡牌时，检查此 tag 是否存在，若存在则清除缓存并刷新文本。

写入方未在客户端代码中——tag 值由服务端设置，推测在卡牌效果需要动态改变文本构建逻辑时写入。dbf 中 5 张卡牌静态配置值为 8，说明此 tag 也可通过 dbf 预配置。

## 代码引用

### EntityDef.cs — GetCardTextBuilder()（行：221-237）

```csharp
public CardTextBuilder GetCardTextBuilder()
{
    if (this.m_cardTextBuilder == null)
    {
        if (base.HasTag(GAME_TAG.OVERRIDECARDTEXTBUILDER))
        {
            this.m_cardTextBuilder = CardTextBuilderFactory.Create((Assets.Card.CardTextBuilderType)base.GetTag(GAME_TAG.OVERRIDECARDTEXTBUILDER));
        }
        else
        {
            CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(base.m_cardId);
            if (cardRecord != null)
            {
                this.m_cardTextBuilder = CardTextBuilderFactory.Create(cardRecord.CardTextBuilderType);
            }
        }
    }
```

核心构建器选择逻辑：HasTag 检查 → GetTag 取值 → CardTextBuilderFactory.Create。优先使用 override 值，回退到 card DB 的默认值。

### CardTextBuilder.cs — OnTagChange()（行：171-191）

```csharp
public virtual void OnTagChange(global::Card card, TagDelta tagChange)
{
    GAME_TAG tag = (GAME_TAG)tagChange.tag;
    if (tag != GAME_TAG.CURRENT_SPELLPOWER_BASE)
    {
        if (tag == GAME_TAG.OVERRIDECARDTEXTBUILDER && card != null && card.GetActor() != null)
        {
            Actor actor = card.GetActor();
            if (actor.GetEntity() != null && actor.GetEntity().GetEntityDef() != null)
            {
                actor.GetEntity().GetEntityDef().ClearCardTextBuilder();
            }
            actor.UpdatePowersText();
            return;
        }
    }
```

Tag 变化时清除缓存的 CardTextBuilder 并通过 actor 刷新文本显示。

### Card.cs — OnTagChanged()（行：3100-3121）

```csharp
if (tag != GAME_TAG.OVERRIDECARDTEXTBUILDER)
{
    // ... goto skip ...
}
else
{
    global::Entity entity = this.m_entity;
    if (entity == null)
    {
        goto IL_A24;
    }
    EntityDef entityDef = entity.GetEntityDef();
    if (entityDef == null)
    {
        goto IL_A24;
    }
    entityDef.ClearCardTextBuilder();
    goto IL_A24;
}
```

在 Card 层的 OnTagChanged 长链中匹配 OVERRIDECARDTEXTBUILDER，清除 EntityDef 的缓存。

### TeammateViewer.cs — UpdateCardTextBuilder()（行：394-409）

```csharp
protected void UpdateCardTextBuilder(Actor actor)
{
    if (actor.GetEntity() == null)
    {
        return;
    }
    if (!actor.GetEntity().HasTag(GAME_TAG.OVERRIDECARDTEXTBUILDER))
    {
        return;
    }
    if (actor.GetEntity().GetEntityDef() != null)
    {
        actor.GetEntity().GetEntityDef().ClearCardTextBuilder();
    }
    actor.UpdatePowersText();
}
```

队友观察者中更新卡牌显示时，检查 HasTag 并刷新文本。

### GAME_TAG.cs — 枚举定义（行：675）
```csharp
OVERRIDECARDTEXTBUILDER,
```

## 值语义

- **类型**：整数（`CardTextBuilderType` 枚举值）
- **含义**：指定要使用的 CardTextBuilder 类型。值 0 或缺失时使用卡牌数据库默认类型
- **生命周期**：可静态配置（dbf 中 5 张卡牌有值 8）和/或运行时由服务端动态设置。客户端读取并在 tag 变化时清除缓存、刷新 UI

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 5 | 5 张卡牌静态配置此 tag，全部值为 8；全部为非引用 tag |

5 张卡牌（cardId 57329、57413、57416、57419、57427）在 dbf 中配置了相同的 CardTextBuilderType=8。这些卡牌可能共享一种特殊的文本构建逻辑。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERRIDECARDNAME | 781 | 同为覆盖类 tag——OVERRIDECARDNAME 覆盖名称，OVERRIDECARDTEXTBUILDER 覆盖文本构建逻辑 |
