# COLOSSAL_LIMB_ON_LEFT (2469)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 5 records (CARD_TAG.json) | `_query_card_tag.py` → 5 cards
> 🔵 客户端可验证

## 机制

COLOSSAL_LIMB_ON_LEFT 是"巨型"（Colossal）随从系统中控制附属肢体（Limb）摆放位置的标记 tag。巨型随从在打出时会在战场两侧召唤附属肢体，此 tag 标记哪些肢体应当放置在左侧。

客户端在两处使用此 tag：
1. **`ZoneHand.cs` 手牌位置计算**：在计算巨型随从的手牌渲染位置时，如果实体持有 `COLOSSAL` tag，进一步检查 `COLOSSAL_LIMB_ON_LEFT` 来决定肢体在手牌区域中的排序方向。
2. **`DisplayCardsInToolip.cs` 提示框显示**：在显示巨型随从的工具提示时，通过 `IsColossalLimbOnTheLeft()` 遍历所有关联的 card actor，检查是否有肢体持有此 tag，以决定工具提示中卡牌的排列顺序（左肢体放左边）。

### 值的来源

5 张肢体卡牌在 `CARD_TAG.json` 中标记为 `COLOSSAL_LIMB_ON_LEFT = 1`。这些是巨型随从附属肢体中"左侧"的部分。推测未标记此 tag 的肢体默认放置在右侧。

### 生命周期

对局开始前由服务端根据 dbf 写入，对局中不变。巨型随从打出后，客户端在渲染手牌和工具提示时读取此 tag 确定肢体位置。

## 代码引用

### ZoneHand.cs — 手牌位置判定（行：584）

```csharp
Entity entity = card.GetEntity();
if (entity.HasTag(GAME_TAG.COLOSSAL))
{
    return entity.HasTag(GAME_TAG.COLOSSAL_LIMB_ON_LEFT);
}
if (card.GetActor() == null
    || card.GetActor().GetMeshRenderer(false) == null)
{
    return false;
}
```

在手牌区域的位置计算中，先检查实体是否是巨型随从（HasTag COLOSSAL）。如果是，则通过 `HasTag(COLOSSAL_LIMB_ON_LEFT)` 决定该实体在排列中的方向——左侧肢体返回 true（排在前面），未标记的（右侧肢体）返回 false（排在后面）。

### DisplayCardsInToolip.cs — 工具提示排列（行：271）

```csharp
private bool IsColossalLimbOnTheLeft()
{
    foreach (Actor actor in this.m_cardActors)
    {
        Entity entity = actor.GetEntity();
        EntityDef entityDef = actor.GetEntityDef();
        if ((entityDef != null
                && entityDef.HasTag(GAME_TAG.COLOSSAL_LIMB_ON_LEFT))
            || (entity != null
                && entity.HasTag(GAME_TAG.COLOSSAL_LIMB_ON_LEFT)))
        {
            return true;
        }
    }
    return false;
}
```

在工具提示显示中，遍历所有关联的 card actor（实体或 EntityDef），检查是否有肢体持有此 tag。只要有一个肢体持有此 tag，返回 true（提示框中左肢体放左边）。同时检查 Entity 和 EntityDef 两层以确保兼容不同数据来源。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COLOSSAL | 2247 | 前置条件——只有持有此 tag 的实体才会进一步检查 LIMB_ON_LEFT |
| DISPLAY_CARD_ON_MOUSEOVER | 1078 | 同一 ZoneHand 方法中与 LIMB_ON_LEFT 同级的备选判断条件 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 该肢体放置在左侧 |
| 0 或不存在 | 非左侧（推测默认放置于对侧位置） |

## dbf

- **CARD_TAG.json**：5 条记录，全部值为 1（标记 5 张巨型随从附属肢体为左侧摆放）。无其他 dbf 来源。
