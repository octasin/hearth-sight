# BACON_DONT_DISPLAY_HP_IN_LEADERBOARD_OR_STATS (4087)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 4 records (CARD_TAG) | `_query_card_tag.py` → 4 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

禁止在酒馆战棋的计分板（Leaderboard）和统计面板中显示附加英雄技能的图标。当 `ADDITIONAL_HERO_POWER_ENTITY_1` (4029) 指向的英雄技能实体拥有此 tag 时，该技能不会在计分板上生成图标。

在 `PlayerLeaderboardPlayerOverlay.SetupAdditionalHeroPowers()` 中：先通过 4029 解析出技能实体，然后如果该实体拥有此 tag，则跳过计分板图标初始化（返回 true 表示成功跳过），否则正常创建图标。

4 张卡牌在 dbf 中配置了此 tag。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupAdditionalHeroPowers()`（行：937）

```csharp
entity = GameState.Get().GetEntity(this.HeroEntity.GetTag(GAME_TAG.ADDITIONAL_HERO_POWER_ENTITY_1));
return (entity != null && entity.HasTag(GAME_TAG.BACON_DONT_DISPLAY_HP_IN_LEADERBOARD_OR_STATS)) || 
	this.InitAditionalHeroPowerdActor(ref this.m_additionalHeroPowerActor, entity);
```

如果实体有 tag → 短路返回 true（不创建计分板图标）。否则正常初始化图标 actor。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ADDITIONAL_HERO_POWER_ENTITY_1 | 4029 | 前置——此 tag 作用于 4029 解析出的技能实体 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 1（存在） | 不在计分板/统计中显示该英雄技能 |
| 不存在 | 正常显示 |

dbf 记录：4 张卡牌。
