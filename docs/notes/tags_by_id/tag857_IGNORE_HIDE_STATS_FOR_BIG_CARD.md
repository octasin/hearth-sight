# IGNORE_HIDE_STATS_FOR_BIG_CARD (857)

## 机制

覆盖"隐藏属性"行为，强制在大卡牌预览（鼠标悬停放大的卡牌详情）中显示该实体的属性数值。

在 BigCard 的 `SetupActor` 方法中，当设置实体信息时，会通过两条路径检查是否需要忽略隐藏属性：

1. **entity 路径**（`ShouldActorUseEntity` 返回 true 时）：检查 entity 的 `IGNORE_HIDE_STATS_FOR_BIG_CARD` tag，或 entity 处于休眠且没有 `HIDE_STATS` tag——两个条件满足其一即忽略隐藏。
2. **entityDef 路径**（`ShouldActorUseEntityDef` 返回 true 时）：检查 entityDef 的 `IGNORE_HIDE_STATS_FOR_BIG_CARD` tag，或 entityDef 处于休眠状态。

两条路径的判断结果最终通过 `actor.SetIgnoreHideStats(ignoreHideStats)` 传递给 Actor 组件，在 UI 渲染时决定是否显示属性。

CARD_TAG 中 3 条记录（cardId: 60148, 48639, 51149），全部值为 1（布尔型）。

### 值的来源

来自 dbf 卡牌数据（静态定义）。

### 生命周期

在卡牌数据加载时读取（EntityDef），随实体初始化传递到游戏内 Entity。在 BigCard.cs 引用范围内未找到 SetTag 调用，推断对局期间不会变化。仅在 UI 渲染时（BigCard.SetupActor）消费，不影响游戏逻辑。

## 代码引用

### BigCard.cs — `SetupActor()`（行：1935-2005，两处引用）

**引用 1（行 1942）— entity 级别检查**：
```csharp
private void SetupActor(Card card, Actor actor)
{
    bool ignoreHideStats = false;
    Entity entity = card.GetEntity();
    if (this.ShouldActorUseEntity(entity))
    {
        actor.SetEntity(entity);
        ignoreHideStats = (entity.HasTag(GAME_TAG.IGNORE_HIDE_STATS_FOR_BIG_CARD) 
            || (entity.IsDormant() && !entity.HasTag(GAME_TAG.HIDE_STATS)));
    }
    // ... (ghost card / alternate card 处理) ...
}
```

entity 路径有两个独立的条件分支（OR 关系）：本 tag 直接忽略隐藏，或休眠且无 HIDE_STATS 时也忽略隐藏。

**引用 2（行 1997）— entityDef 级别检查**：
```csharp
    using (disposableCardDef)
    {
        if (this.ShouldActorUseEntityDef(entity))
        {
            actor.SetEntityDef(entityDef);
            ignoreHideStats = (entityDef.HasTag(GAME_TAG.IGNORE_HIDE_STATS_FOR_BIG_CARD) 
                || entityDef.IsDormant());
        }
        actor.SetPremium(entity.GetPremiumType());
        actor.SetCard(card);
        actor.SetCardDef(disposableCardDef);
        actor.SetIgnoreHideStats(ignoreHideStats);
        // ...
    }
```

entityDef 路径同样有两个独立条件：本 tag 或休眠状态。与 entity 路径的区别在于 entityDef 路径的休眠条件不检查 `HIDE_STATS` tag。

`ShouldActorUseEntity` 和 `ShouldActorUseEntityDef` 的判定逻辑不在本次代码引用范围内。两个路径通常不会同时触发——先尝试 entity 路径，若不满足条件再尝试 entityDef 路径。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_STATS | 258 | 常规隐藏属性 tag；本 tag 覆盖其效果，强制显示属性 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不覆盖隐藏属性行为（默认），按正常逻辑判断是否隐藏属性 |
| 1 | 在大卡牌预览中强制显示实体属性，忽略隐藏属性指令 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 使用此 tag 的 3 张卡牌具体名称 | `_query_card_tag.py` 返回了 cardId（60148, 48639, 51149）但未提供卡牌名称映射 | 可通过 dbf CARD 表按 cardId 查询 |
| 2 | 是否只在 BigCard 场景生效，其他 UI 场景（如卡组编辑器、收藏界面）是否也有类似逻辑 | 搜索范围限定在 coordinator 指定的 1 个代码文件（BigCard.cs），未扩展到其他 UI 系统 | 可能是 BigCard 专用 tag |
| 3 | `ShouldActorUseEntity` 和 `ShouldActorUseEntityDef` 的判定条件 | 这两个方法不在本次代码引用范围内，未展开 | 影响理解两个路径的实际触发场景 |
