# HIDE_STATS (402)

## 机制

隐藏实体的攻击力/生命值/护甲/费用等数值显示——纯 UI 层标记。当实体带有 HIDE_STATS 时，Actor.cs 中所有数值更新路径都检查 HasHideStats()，若为 true 则清空文本并隐藏对应 GameObject。

### 影响范围

HasHideStats() 定义在 Actor.cs 中，内部逻辑：
```csharp
private bool HasHideStats(EntityBase entity)
{
    return !this.m_ignoreHideStats && (entity.HasTag(GAME_TAG.HIDE_STATS) || entity.IsDormant());
}
```

即 HIDE_STATS 与休眠状态等效——休眠实体同样隐藏数值。被隐藏的具体数值类型：

| 隐藏的数值 | Actor.cs 方法 | 额外检查 |
|-----------|--------------|---------|
| 全部数值 | UpdateMinionStatsImmediately() | HasHideStats → 直接 return，跳过所有数值更新 |
| 攻击力(ATK) | UpdateAttackText() | HasHideStats \|\| entity.HasTag(HIDE_ATTACK) |
| 生命值(HEALTH) | UpdateHealthText() / UpdateHealthTextMesh() | HasHideStats \|\| entity.HasTag(HIDE_HEALTH) |
| 护甲(ARMOR) | UpdateArmorText() | HasHideStats |
| 费用(COST) | UpdateCostText() | HasHideStats \|\| entity.HasTag(HIDE_COST) |
| 佣兵等级 | UpdateMercenaryLevelText() | HasHideStats |

### 例外：m_ignoreHideStats

当 `m_ignoreHideStats = true` 时跳过 HideStats 检查——BigCard.cs（大卡详情）中检查 IGNORE_HIDE_STATS_FOR_BIG_CARD 或休眠但无 HIDE_STATS 时 `SetIgnoreHideStats(true)`，确保大卡详情面板始终显示完整数据。

### 星舰特殊处理

HistoryCard.cs 中，星舰卡牌的历史项显示时强制设置 `HIDE_STATS = 0`（同时设置 `HIDE_COST = 1`），即星舰历史记录中显示数值但隐藏费用。

### Zilliax 自定义卡

ZilliaxDeckSideboardTray 和 ZilliaxSideboardDeck 在创建自定义卡牌数据时写入 `HIDE_STATS = 0`。

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 1176 条记录，distinct values: [0, 1, 12]。值 12 的具体含义在代码中无按值 switch 的逻辑——所有检查统一用 HasTag 布尔判断（非零即为隐藏）。41 条 isPowerKeywordTag 记录。

### 生命周期

- 对局开始：从 dbf 中的 HIDE_STATS 值初始化
- 对局中：可被效果设置/清除（如 HistoryCard.cs 中 `SetTag(HIDE_STATS, 0)` 强制取消隐藏）
- 客户端：Actor.cs 中所有 Update*Text() 调用链均检查 HasHideStats()
- BigCard.cs：通过 m_ignoreHideStats 可覆盖此检查

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
// Token: 0x040109FD RID: 68093
HIDE_STATS = 402,
```

### Actor.cs — `HasHideStats()` 核心判断（行 470）
```csharp
private bool HasHideStats(EntityBase entity)
{
    return !this.m_ignoreHideStats && (entity.HasTag(GAME_TAG.HIDE_STATS) || entity.IsDormant());
}
```
统一的隐藏判断函数——被所有数值更新方法调用。HIDE_STATS 或休眠均触发隐藏。

### Actor.cs — `UpdateMinionStatsImmediately()` 整体跳过（行 3197-3200）
```csharp
public void UpdateMinionStatsImmediately()
{
    if (this.m_entity == null || !this.m_entity.IsMinion() || this.HasHideStats(this.m_entity))
    {
        return;
    }
    // ... 分别更新攻击、生命等数值 ...
}
```
HasHideStats 为真时直接返回，不更新任何数值——这是最早的检查点。

### HistoryCard.cs — 星舰强制取消隐藏（行 67-68）
```csharp
if (this.m_entity != null && this.m_entity.IsStarship())
{
    this.m_entity.SetTag(GAME_TAG.HIDE_COST, 1);
    this.m_entity.SetTag(GAME_TAG.HIDE_STATS, 0);
}
```
星舰的历史记录卡片中：隐藏费用但取消数值隐藏（SetTag 为 0）。

### BigCard.cs — 大卡详情忽略隐藏（行 1942）
```csharp
ignoreHideStats = (entity.HasTag(GAME_TAG.IGNORE_HIDE_STATS_FOR_BIG_CARD) || (entity.IsDormant() && !entity.HasTag(GAME_TAG.HIDE_STATS)));
// ... later:
actor.SetIgnoreHideStats(ignoreHideStats);
```
大卡详情面板设置 m_ignoreHideStats=true 的情况：1) 有 IGNORE_HIDE_STATS_FOR_BIG_CARD tag；2) 休眠但未显式设置 HIDE_STATS。

### ZilliaxDeckSideboardTray.cs — 自定义卡数据（行 254）
```csharp
map[GAME_TAG.HIDE_STATS] = 0;
```
Zilliax 侧板创建自定义模块卡时，写入 HIDE_STATS=0。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_ATTACK | 683 | 单独隐藏攻击力——比 HIDE_STATS 更细粒度的控制 |
| HIDE_HEALTH | 682 | 单独隐藏生命值——同理 |
| HIDE_COST | 684 | 单独隐藏费用——同理 |
| IGNORE_HIDE_STATS_FOR_BIG_CARD | 857 | 大卡忽略隐藏——覆盖 HIDE_STATS 的例外标记 |

## 值语义

**类型**：数值（布尔语义——HasTag 判断非零即隐藏）

| 值 | 含义 |
|----|------|
| 0 | 正常显示数值 |
| 1 | 隐藏全部数值（攻击/生命/护甲/费用） |
| 12 | 隐藏数值（可能与特定 UI 组合有关——推测） |

dbf 中 1176 条记录，distinct values: [0, 1, 12]。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 值 12 的具体语义——是位掩码还是独立的值编码 | 代码中没有按具体值做 switch 的逻辑，统一用 HasTag 布尔判断（非零即生效） | dbf 中有 41 条 isPowerKeywordTag 记录使用值 12；推测可能与更细粒度的"隐藏部分内容"有关 |
