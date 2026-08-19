# FAN_LINK (3052)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 5 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

FAN_LINK 标记一张卡牌与另一张卡牌之间存在"Fan"链接关系，用于在游戏 UI 中展示两个关联实体之间的视觉效果（如连线 spell）。

消费逻辑分为路径：

**FanLinkToFanFavoritedSpell（主要消费点）**：获取法术特效的目标列表时，如果 source entity 拥有 FAN_LINK tag，则通过 GetTag 获取其值——该值是一个 entity ID，表示链接的目标实体。将该目标实体的 card gameObject 添加到特效目标列表中。如果 source 本身没有 FAN_LINK 但它的 attachment（附属物/光环）有，则从 attachment 的 GetTag 读取链接目标。

**Card 的视觉效果**：随从渲染时，如果 entity 自身或它的 enchantments 有 FAN_LINK tag，则激活 `SpellType.FAN_LINK` 法术特效，显示连线视觉效果。

dbf 中无记录——这是一个纯运行时 tag，值由服务端 power 脚本动态写入（存储链接目标的 entity ID）。

### 值的来源

运行时由服务端设置，值存储链接目标的 entity ID（整数）。客户端通过 GetTag 读取该 ID 来定位链接目标的 card 对象。

### 生命周期

推测由服务端在需要建立 Fan 链接关系时写入对应实体的 tag。在 FanLinkToFanFavoritedSpell 和 Card 视觉效果中被读取。写入和清除逻辑未在客户端代码中——完全由服务端控制。

## 代码引用

### FanLinkToFanFavoritedSpell.cs — 获取链接目标（行：9-48）

```csharp
protected override void GetAllTargets(Entity source, List<GameObject> targets)
{
    if (source == null || targets == null)
    {
        return;
    }
    if (source.HasTag(GAME_TAG.FAN_LINK))
    {
        source.GetCard();
        source.GetEnchantments();
        Entity entity = GameState.Get().GetEntity(source.GetTag(GAME_TAG.FAN_LINK));
        if (entity != null)
        {
            Card card = entity.GetCard();
            if (card != null)
            {
                targets.Add(card.gameObject);
            }
        }
    }
    else
    {
        foreach (Entity entity2 in source.GetAttachments())
        {
            if (entity2.HasTag(GAME_TAG.FAN_LINK))
            {
                Entity entity3 = GameState.Get().GetEntity(entity2.GetTag(GAME_TAG.FAN_LINK));
                if (entity3 != null)
                {
                    Card card2 = entity3.GetCard();
                    if (card2 != null)
                    {
                        targets.Add(card2.gameObject);
                    }
                }
            }
        }
    }
    targets.Add(source.GetCard().gameObject);
}
```

消费代码：完整示了 FAN_LINK 的两条消费路径：(1) source 自身有 tag → 用 GetTag 值作为 entity ID 查找链接目标；(2) source 的 attachment 有 tag → 从 attachment 的 GetTag 读取目标。两条路径都将目标的 card 加入特效 target 列表。

### Card.cs — 激活 FAN_LINK 连线特效（行：864-872）

```csharp
if (this.m_entity.HasTag(GAME_TAG.FAN_LINK) || this.m_entity.DoEnchantmentsHaveTag(GAME_TAG.FAN_LINK))
{
    Spell spell3 = this.m_actor.GetSpell(SpellType.FAN_LINK);
    if (spell3)
    {
        spell3.SetSource(base.gameObject);
        spell3.Activate();
    }
}
```

消费代码：两个并列检查——entity 自身或其 enchantments 拥有 FAN_LINK tag 时，激活 `SpellType.FAN_LINK` 连线特效。

## 关联 tag

该 tag 在代码中独立使用，未发现与其他 tag 的直接代码关联。FanLinkToFanFavoritedSpell 类继承自 `MouseOverLinkSpell`，Card.cs 中使用的是独立的 `SpellType.FAN_LINK` 枚举值。概念上类似 MAGTHERIDON_LINK（同一 Card.cs 方法中前紧邻的 spell 激活逻辑），两者都是 link 类视觉效果但使用不同的 tag 体系。无直接代码关联 tag。

## 值语义

**类型**：引用（entity ID）

| 值 | 含义 |
|----|------|
| > 0 的 entity ID | 链接目标实体的 ID——`GameState.Get().GetEntity(value)` 返回该实体 |
| 0 / 无此 tag | 不存在 Fan 链接关系 |
