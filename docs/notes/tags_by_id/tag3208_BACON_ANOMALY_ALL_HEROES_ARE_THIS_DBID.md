# BACON_ANOMALY_ALL_HEROES_ARE_THIS_DBID (3208)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

## 机制

此 tag 标记 Battlegrounds Anomaly 规则中的一个特殊效果：**所有玩家的英雄都是同一张特定卡牌**。当对局激活了此类型的 anomaly 时，该 anomaly 卡牌的 EntityDef 上会带有此 tag，其 tag 值指向玩家统一使用的英雄卡牌 DBID。

客户端唯一消费点在 `TB_BaconShop.IsAllHeroesTheSameThisGame()`：读取 `BACON_GLOBAL_ANOMALY_DBID`（2897）获取当前 anomaly ID，然后用 `DefLoader` 加载该 anomaly 的 `EntityDef`，检查其是否带有此 tag。返回 true 时，游戏逻辑会跳过换牌阶段的多余槽位填充（`GetNumberOfFakeMulliganCardsToShowOnLeft` 返回 0，表示不需要左侧假卡占位）。

这个 tag 是"标记 tag 的 tag"——不直接存在于游戏对局实体上，而是用于标记 anomaly 的 EntityDef 具有"统一英雄"属性。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置：2 张卡牌（ID 102748、118669）带有此 tag，值分别为 71908 和 113310——推测这些值是目标英雄卡牌的 DBID。客户端通过 `DefLoader.GetFullDef(tag)` 加载 anomaly 定义后读取。

### 生命周期

在游戏开始时（换牌/Mulligan 阶段），`IsAllHeroesTheSameThisGame()` 被调用一次，加载 anomaly 的 EntityDef 检查此 tag。对局中不会变化。

## 代码引用

### TB_BaconShop.cs — `IsAllHeroesTheSameThisGame()`（行：762-775）

```csharp
public bool IsAllHeroesTheSameThisGame()
{
    int tag = base.GetTag(GAME_TAG.BACON_GLOBAL_ANOMALY_DBID);
    if (tag == 0)
    {
        return false;
    }
    bool result;
    using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(tag))
    {
        result = fullDef.EntityDef.HasTag(GAME_TAG.BACON_ANOMALY_ALL_HEROES_ARE_THIS_DBID);
    }
    return result;
}
```

先读取 `BACON_GLOBAL_ANOMALY_DBID` 获取当前 anomaly 的卡牌 ID，然后加载该卡牌的 EntityDef，检查是否带有此 tag。0 表示无 anomaly，直接返回 false。

### TB_BaconShop.cs — `GetNumberOfFakeMulliganCardsToShowOnLeft()`（行：778-789）

```csharp
public override int GetNumberOfFakeMulliganCardsToShowOnLeft(int numOriginalCards)
{
    if (this.IsAllHeroesTheSameThisGame())
    {
        return 0;
    }
    if (numOriginalCards >= 3)
    {
        return 0;
    }
    return 1;
}
```

当 `IsAllHeroesTheSameThisGame()` 返回 true（即 anomaly EntityDef 上带有此 tag）时，mulligan 左侧不显示假卡占位——因为所有玩家使用同一英雄，不需要额外的换牌槽位。

### GAME_TAG.cs — 枚举定义（行：1885）

```csharp
BACON_ANOMALY_ALL_HEROES_ARE_THIS_DBID = 3208,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_GLOBAL_ANOMALY_DBID | 2897 | 前驱 tag——先读取此 tag 获取 anomaly ID，再加载该 anomaly 的 EntityDef 检查本 tag |

## 值语义

**类型**：数值（卡牌 DBID 引用）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 当前 anomaly 不包含"统一英雄"效果 |
| >0 | 目标英雄卡牌的 DBID——所有玩家将统一使用此英雄（从名称和用法推断） |

### CARD_TAG 记录

2 张卡牌带有此 tag：

| 卡牌 ID | Tag 值 |
|---------|--------|
| 102748 | 71908 |
| 118669 | 113310 |
