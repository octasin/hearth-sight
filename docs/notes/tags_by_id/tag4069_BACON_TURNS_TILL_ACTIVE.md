# BACON_TURNS_TILL_ACTIVE (4069)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 10 records (CARD_TAG) | `_query_card_tag.py` → 10 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

记录酒馆战棋中"异常（Anomaly）效果"激活前剩余的回合数。此 tag 是一个倒计时计数器——值表示还需要多少回合该异常才会生效。当值为 0 时，异常已激活。

在 UI 层面：
- **AnomalyWidget**：读取此 tag 值显示锁定图标（tag > 0 时显示锁，表示尚未激活）和激活/解锁的 VFX 特效（tag == 1 时触发解锁特效）。
- **Card.OnTagChanged**：当 tag 值变化时，通过 AnomalyWidget 组件刷新 UI。
- **TeammateHeroViewer**：通过 `UpdateTurnsTillActiveState(tag == 0)` 更新队友视图中异常的激活状态显示。

10 张卡牌在 dbf 中配置了此 tag，tagValue 从 0 到不同值（表示各自的等待回合数）。

值的来源：卡牌数据静态配置初始值（CARD_TAG）。对局中由服务端每回合递减。

## 代码引用

### AnomalyWidget.cs — `UpdateVFX()`（行：87-94）

```csharp
int tag = this.m_actor.GetEntity().GetTag(GAME_TAG.BACON_TURNS_TILL_ACTIVE);
if (this.m_lockIcon != null && tag > 0)
{
	this.m_lockIcon.SetActive(true);
}
if (this.m_lockVFXPlayerMaker != null)
{
	if (tag == 1)
```

tag > 0 → 显示锁定图标。tag == 1 → 触发预解锁 VFX。

### TeammateHeroViewer.cs — 更新异常状态（行：239）

```csharp
AnomalyWidget component = actor.GetComponent<AnomalyWidget>();
if (component != null)
{
	component.UpdateTurnsTillActiveState(actor.GetEntity().GetTag(GAME_TAG.BACON_TURNS_TILL_ACTIVE) == 0);
}
```

`tag == 0` 表示异常已激活，传入 true 给 UpdateTurnsTillActiveState。

### Card.cs — `OnTagChanged()`（行：3390, 3398-3399）

此 tag 的变化触发 Card 的 AnomalyWidget 组件刷新 UI 状态。

## 关联 tag

无明确关联 tag。

## 值语义

**类型**：数值（倒计时）

| 值 | 含义 |
|----|------|
| 0 | 异常已激活，无剩余等待回合 |
| N (>0) | 还需 N 回合异常才激活 |

dbf 记录：10 张卡牌。值由服务端每回合递减至 0。
