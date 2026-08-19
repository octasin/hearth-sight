# BACON_HEROPOWER_BASE_HERO_ID (2376)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 154 records (CARD_TAG.json) | `_query_card_tag.py` → 154 cards
> 🔵 客户端可验证

## 机制

BACON_HEROPOWER_BASE_HERO_ID 存储酒馆战棋英雄技能（Hero Power）所属的基础英雄卡牌 ID。从游戏设计知，战棋中每个英雄有一个基础版本和多个皮肤（Skin）变体，皮肤可以更换技能外观但技能仍归属于基础英雄——此 tag 建立了英雄技能到基础英雄的反向引用。

客户端在 `BigCard.cs` 的 `SetupActor()` 方法中读取此 tag：当某张卡牌标记了 `BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD`（以进化大卡形式展示英雄技能/伙伴）时，系统通过英雄技能实体读取 `BACON_HEROPOWER_BASE_HERO_ID` 获取基础英雄的卡牌 ID，然后用 `DefLoader` 加载该英雄的 `EntityDef` 用于 UI 展示。

### 值的来源

值由 dbf 静态配置：154 张英雄技能卡牌在 `CARD_TAG.json` 中标记了此 tag，tag 值为对应基础英雄的卡牌 ID（cardId）。值各不相同，每张技能卡牌指向其所属的基础英雄。

### 生命周期

对局开始前由服务端根据 dbf 配置写入，对局中不变。客户端在需要展示英雄技能/伙伴的进化大卡时读取此 tag。

## 代码引用

### BigCard.cs — `SetupActor()`（行：2053）

```csharp
if (entityDef2.HasTag(GAME_TAG.BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD)
    && entity2 != null
    && !(actor.GetCard().GetZone() is ZoneTeammatePlay))
{
    Entity heroPower = entity2.GetHeroPower();
    if (heroPower != null)
    {
        int tag = heroPower.GetTag(GAME_TAG.BACON_HEROPOWER_BASE_HERO_ID);
        EntityDef entityDef3 = DefLoader.Get().GetEntityDef(tag, true);
        if (entityDef3 == null)
        {
            Log.Gameplay.PrintError(
                "BigCard.SetupActor(): Unable to load EntityDef for card ID {0}.",
                new object[] { tag });
        }
        else
        {
```

当实体持有 `BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD` tag 时，从英雄技能实体读取 `BACON_HEROPOWER_BASE_HERO_ID` 获得基础英雄的 cardId，通过 `DefLoader.GetEntityDef(tag)` 加载对应的 EntityDef。如果加载失败，记录错误日志。此逻辑用于在"进化大卡"模式下正确展示英雄信息。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD | 2943 | 前置条件——只有持有此 tag 的实体才会触发 BASE_HERO_ID 的查询 |
| BACON_PLAYER_NUM_HERO_BUDDIES_GAINED | 2346 | 同一 BigCard 方法中的兄弟读取——两者配合构建进化大卡的展示信息 |

## 值语义

**类型**：数值（引用——卡牌 ID）

| 值 | 含义 |
|----|------|
| 具体 cardId（如 67553） | 该英雄技能所属基础英雄的卡牌 ID |

## dbf

- **CARD_TAG.json**：154 条记录，每条 tag 值为一个 cardId（基础英雄 ID）。值分布广泛，不同英雄有不同 ID。部分英雄有多个技能卡牌指向同一基础英雄 ID（如 cardId=57893 有 11 条记录）。无其他 dbf 来源。
