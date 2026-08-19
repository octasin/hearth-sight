# IS_ALTERNATE_HEROPOWER (3130)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 1 record (CARD_TAG 1) | `_query_card_tag.py` → 1 card
> 🔵 客户端可验证

## 机制

IS_ALTERNATE_HEROPOWER 标记一张英雄牌是否使用替代（alternate）英雄技能动画。在 `Card.NotifyOfHeroPowerPlayed()` 方法中，当英雄技能被使用时，此 tag 区分播放哪种动画。

判断逻辑（行 214）：读取 source entity 的 IS_ALTERNATE_HEROPOWER tag——如果值为 1，播放 `LegendaryHeroAnimations.HeroPowerAlt`（替代动画）；否则播放 `LegendaryHeroAnimations.HeroPower`（默认动画）。

该 tag 仅在 dbf 中有一条记录（cardId 1622），值为 1。推测仅特定的英雄皮肤或英雄卡牌拥有替代英雄技能动画。

### 值的来源

dbf 静态配置（CARD_TAG 表）。1 张卡牌预设为 1。

### 生命周期

对局开始时随卡牌定义加载。在英雄技能被使用时的动画播放过程中被读取。写入方未在客户端代码中，推测对局中值不变。

## 代码引用

### Card.cs — `NotifyOfHeroPowerPlayed()`（行：212-220）

```csharp
public void NotifyOfHeroPowerPlayed(global::Entity source, global::Entity target)
{
    if (source.GetTag(GAME_TAG.IS_ALTERNATE_HEROPOWER) == 1)
    {
        this.ActivateLegendaryHeroAnimEvent(LegendaryHeroAnimations.HeroPowerAlt);
        return;
    }
    this.ActivateLegendaryHeroAnimEvent(LegendaryHeroAnimations.HeroPower);
}
```

消费代码：简单的 if-else——值为 1 时走替代动画路径，否则走默认动画。tag 值需精确等于 1（非简单布尔检查）。

## 关联 tag

无直接代码关联 tag。此 tag 仅控制动画路径选择，未与其他 tag 交互。

## 值语义

**类型**：布尔（精确等于 1 的整数判断）

| 值 | 含义 |
|----|------|
| 1 | 使用替代英雄技能动画（HeroPowerAlt） |
| 0 / 其他 | 使用默认英雄技能动画（HeroPower） |

## dbf

1 条记录，来自 CARD_TAG，值为 1。仅 cardId 1622 拥有此 tag。
