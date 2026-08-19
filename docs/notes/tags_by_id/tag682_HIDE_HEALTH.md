# HIDE_HEALTH (682)

## 机制

隐藏生命值显示——UI 层标记，单独隐藏实体的生命值数字。是 HIDE_STATS (402) 的更细粒度替代：HIDE_STATS 隐藏全部数值（攻击/生命/护甲/费用），HIDE_HEALTH 仅隐藏生命值。

Actor 在三个渲染路径中都检查此 tag：

1. **初始化渲染**（`UpdateHealthTextMesh(EntityDef)`，行 2976）：卡牌入场时根据 EntityDef 决定是否显示生命值
2. **实时更新**（`UpdateMinionStatsImmediately()`，行 3205）：对局中随从数值变化时重新渲染
3. **实体更新**（`UpdateHealthTextMesh(Entity)`，行 3698）：通过 entity 引用更新生命值文本时检查

此外，Hearthstone/UI/Card.cs 在设置 actor gem object 可见性时写入此 tag（行 887），CollectionUtils 在填充召唤随从的 CardDataModel 时也写入（行 526）。

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 28 条记录，全部 tagValue=1。

运行时由以下路径写入：
- Card.cs（卡牌 UI）：根据 actor gem object 可见性设定
- CollectionUtils.cs（收藏工具）：填充召唤随从的 CardDataModel 时设定

### 生命周期

- 对局开始：从 dbf 初始化
- 运行时：Card.cs 根据 UI 可见性动态 SetTag
- 客户端渲染：Actor.cs 在三个路径中检查，决定是否渲染生命值数字

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
// Token: 0x04010C0E RID: 68622
HIDE_HEALTH,
// sequential ID = 682 (after CORRUPTED = 681, before HIDE_ATTACK = 683)
```

### Actor.cs — `UpdateHealthTextMesh(EntityDef)`（行 2976）
```csharp
if (this.HasHideStats(entityDef) || entityDef.HasTag(GAME_TAG.HIDE_HEALTH)
    || (entityDef.IsHero() && this.m_healthDisplayRequiresHeroCard && this.m_card == null))
{
    this.m_healthTextMesh.Text = "";
    this.m_healthTextMesh.gameObject.SetActive(false);
    gemObject = GameObjectUtils.FindComponentInThisOrParents<GemObject>(this.m_healthTextMesh.gameObject);
    if (gemObject != null)
    {
        gemObject.Hide();
        gemObject.SetHideNumberFlag(true);
    }
    return;
}
```
卡牌入场时根据 EntityDef 初始化生命值显示——HIDE_HEALTH 时清空文本并隐藏 gameObject。

### Actor.cs — `UpdateMinionStatsImmediately()`（行 3205）
```csharp
if (this.m_healthTextMesh != null && !this.m_entity.HasTag(GAME_TAG.HIDE_HEALTH))
{
    // ... 更新生命值显示 ...
}
```
对局中随从数值变化时，仅在未设置 HIDE_HEALTH 的情况下才更新生命值文本。

### Actor.cs — `UpdateHealthTextMesh(Entity)`（行 3698）
```csharp
if (this.HasHideStats(entity) || entity.HasTag(GAME_TAG.HIDE_HEALTH))
{
    this.UpdateNumberText(this.m_healthTextMesh, "", true, true);
    return;
}
```
通过 Entity 引用更新生命值时检查——与 EntityDef 版本的逻辑一致。

### CollectionUtils.cs — `PopulateSummonedMinionStatsOnCardDataModel()`（行 526）
```csharp
CollectionUtils.UpdateCardTag(cardDataModel, GAME_TAG.HIDE_HEALTH, 0,
    summonedMinionStats.Item1 ? 0 : 1, false, false, false);
```
填充召唤随从的 CardDataModel 时，根据是否展示随从数值来设定 HIDE_HEALTH。

### Hearthstone/UI/Card.cs — gem 可见性处理（行 887）
```csharp
EntityDef entityDef2 = this.m_cardActor.GetEntityDef();
if (entityDef2 != null)
{
    entityDef2.SetTag(GAME_TAG.HIDE_HEALTH, 1);
}
```
当 card actor 的 healthObject 被隐藏时，在 EntityDef 上写入 HIDE_HEALTH=1。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_STATS | 402 | 隐藏全部数值——HIDE_HEALTH 是更细粒度的单独控制 |
| HIDE_ATTACK | 683 | 隐藏攻击力——对称的单独控制 tag |
| HIDE_HEALTH_NUMBER | 3471 | 相关但不相同——隐藏生命值数字但保留生命值条（如回合结束时的英雄生命值显示） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常显示生命值 |
| 1 | 隐藏生命值数字 |

dbf 中 28 条记录，全部值为 1。

## 未确认汇总

无。Actor.cs、CollectionUtils.cs、Card.cs 中完整覆盖了消费端和写入端的逻辑。
