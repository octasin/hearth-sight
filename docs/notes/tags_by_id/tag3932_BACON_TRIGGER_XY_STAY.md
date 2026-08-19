# BACON_TRIGGER_XY_STAY (3932)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG) | `_query_card_tag.py` → 2 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

控制酒馆战棋中某些随从的触发特效类型。当随从拥有此 tag 时，其触发动画使用 `TRIGGER_XY_STAY` 类型——触发器特效在触发位置保持显示，而不是播完即消失（与 `BACON_TRIGGER_XY` 的 `TRIGGER_XY` 效果不同）。

在 `Entity.GetTriggerSpellType()` 中，此 tag 的检查优先级最高（排在 `BACON_TRIGGER_XY` 之前），意味着同时拥有多个触发类型 tag 时，此 tag 胜出。

值的来源：2 张卡牌在 dbf 中配置了此 tag（tagValue = 1）。写入方为卡牌数据静态配置。

### 生命周期

随从实体创建时从卡牌数据加载。对局过程中不会改变。

## 代码引用

### Entity.cs — `GetTriggerSpellType()`（行：3585-3588）

```csharp
public SpellType GetTriggerSpellType()
{
	GameState gameState = GameState.Get();
	GameMgr gameMgr = GameMgr.Get();
	if (gameMgr != null && gameMgr.IsBattlegrounds() && gameState != null)
	{
		if (base.HasTag(GAME_TAG.BACON_TRIGGER_XY_STAY))
		{
			return SpellType.TRIGGER_XY_STAY;
		}
		if (base.HasTag(GAME_TAG.BACON_TRIGGER_XY))
		{
			return SpellType.TRIGGER_XY;
		}
		if (base.HasTag(GAME_TAG.BACON_TRIGGER_UPBEAT))
		{
			return SpellType.TRIGGER_UPBEAT;
		}
```

仅在酒馆战棋对局中生效。此 tag 的检查排在最前面，优先级高于 `BACON_TRIGGER_XY` (3047) 和 `BACON_TRIGGER_UPBEAT` (3046)。返回的 `SpellType.TRIGGER_XY_STAY` 驱动触发视觉特效的播放行为——特效保持在触发位置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRIGGER_XY | 3047 | 同函数——类似触发特效类型，优先级低于此 tag |
| BACON_TRIGGER_UPBEAT | 3046 | 同函数——Upbeat 触发特效类型，优先级更低 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 1（存在） | 使用 TRIGGER_XY_STAY 触发特效——特效保持在触发位置 |
| 不存在 | 不适用此特效类型 |

dbf 记录：2 张卡牌（cardId: 102092, 118673），tagValue 均为 1。
