# CORNER_REPLACEMENT_TYPE (3564)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 7 files, 10 call sites
> `_query_dbf_tag.py` → 28 records (CARD_TAG.json) | `_query_card_tag.py` → 28 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

此 tag 标记玩家使用的英雄皮肤的"神话英雄类型"（Mythic Hero Type）。神话英雄是炉石传说中的高级英雄皮肤类别，拥有自定义的角落法术特效、专属配乐和替换的 UI 美术资源。

客户端通过此 tag 的值（对应 `CornerReplacementSpellType` 枚举）在多个子系统中加载替换资源：

- **角落法术替换**：`CornerSpellReplacementManager` 读取双方玩家的此 tag，加载对应的角落法术特效（如棋盘四周的粒子效果）
- **Actor 替换**：`ActorNames.GetNameWithPremiumType()` 读取此 tag 获取替换的 Actor prefab（如英雄技能图标、历史记录中的英雄头像等）
- **Mulligan 配乐**：`GameEntity.StartMulliganSoundtracks()` 根据此 tag 选择神话英雄专属的开场配乐
- **卡组选择界面**：`AbsDeckPickerTrayDisplay` 和 `DraftDisplay` 读取此 tag 确定神话英雄类型，用于加载正确的牌组数据和竞技场选择界面资源

此 tag 的值来自 dbf（`CARD_TAG` 表），28 张英雄卡牌携带此 tag，值分布在 1-13（对应 `CornerReplacementSpellType` 枚举的不同神话英雄类型）。值 0（NONE）表示普通英雄皮肤。

### 值的来源

dbf 静态配置（`CARD_TAG` 表，28 条记录）。值范围 1-13，对应 `CornerReplacementSpellType` 枚举。不同值映射到 `CornerReplacementConfig` 中的不同资源集（Actor、Spell、Music）。写入方为数据配置，非运行时代码设置。

### 生命周期

对局中不变。在英雄选择阶段确定，整个对局期间保持不变。客户端在多个系统初始化阶段读取此值以加载对应资源。

## 代码引用

### 英雄分类 — 工具方法

#### GameUtils.cs — `IsMythicHero()`（行：3748）
```csharp
public static bool IsMythicHero(EntityDef entityDef)
{
	return entityDef != null && entityDef.GetTag<CornerReplacementSpellType>(GAME_TAG.CORNER_REPLACEMENT_TYPE) > CornerReplacementSpellType.NONE;
}
```

工具方法（行 3748）：判断 EntityDef 是否为神话英雄。通过强类型泛型 `GetTag<CornerReplacementSpellType>` 读取 tag 值，> NONE（0）即为神话英雄。

### 角落法术系统

#### CornerSpellReplacementManager.cs — 双方玩家角落法术（行：40, 48）
```csharp
CornerReplacementContext cornerReplacementContext = new CornerReplacementContext
{
	cornerReplacementSpellType = (CornerReplacementSpellType)playerBySide.GetTag(GAME_TAG.CORNER_REPLACEMENT_TYPE),
	cornerReplacementPetType = (CornerReplacementPetType)((record != null) ? record.CornerId : 0)
};
friendlyNewContext = cornerReplacementContext;
// ... (opposing side)
cornerReplacementSpellType = (CornerReplacementSpellType)playerBySide2.GetTag(GAME_TAG.CORNER_REPLACEMENT_TYPE),
```

读取双方玩家的 tag（行 40、48），构建 `CornerReplacementContext` 并传给 `UpdateCornerSpellReplacements()`。角落法术特效因此对双方玩家各自独立。

### Actor 资源替换

#### ActorNames.cs — 获取替换 Actor prefab（行：646, 661）
```csharp
if (player != null)
{
	CornerReplacementSpellType tag = player.GetTag<CornerReplacementSpellType>(GAME_TAG.CORNER_REPLACEMENT_TYPE);
	if (tag != CornerReplacementSpellType.NONE)
	{
		text = CornerReplacementConfig.Get().GetActor(tag, actorName, premiumType);
		if (text != null) { return text; }
	}
}
// ... (cardId fallback)
CornerReplacementSpellType tag2 = entityDef.GetTag<CornerReplacementSpellType>(GAME_TAG.CORNER_REPLACEMENT_TYPE);
```

`GetNameWithPremiumType` 方法（行 646、661）通过此 tag 查找神话英雄的替换 Actor prefab。首先从玩家实体读取，其次从 EntityDef（通过 cardId 查找）作为 fallback。

### 配乐系统

#### GameEntity.cs — Mulligan 配乐选择（行：1573）
```csharp
CornerReplacementSpellType tag = (CornerReplacementSpellType)heroCard.GetEntity().GetTag(GAME_TAG.CORNER_REPLACEMENT_TYPE);
if (tag != CornerReplacementSpellType.NONE)
{
	MusicPlaylistType mulliganMusic = CornerReplacementConfig.Get().GetMulliganMusic(tag);
	if (mulliganMusic != MusicPlaylistType.Invalid)
	{
		MusicManager.Get().StartPlaylist(mulliganMusic);
		return;
	}
}
```

开局 Mulligan 阶段（行 1573）：从英雄卡牌的实体读取此 tag，查询 `CornerReplacementConfig` 获取专属配乐并播放。

### 卡组/竞技场选择界面

#### AbsDeckPickerTrayDisplay.cs — 神话英雄牌组加载（行：1487）
```csharp
CornerReplacementSpellType tag = entityDef.GetTag<CornerReplacementSpellType>(GAME_TAG.CORNER_REPLACEMENT_TYPE);
if (tag == CornerReplacementSpellType.NONE)
{
	Debug.LogErrorFormat("LoadMythicHeroDeckData - {0} is not a mythic hero type", ...);
	return null;
}
```

神话英雄专用牌组数据加载（行 1487）：读取 hero power EntityDef 的 tag，若为 NONE 则报错退出，确保只有真正的神话英雄才走此路径。

#### DraftDisplay.cs — 竞技场英雄选择（行：3393）
```csharp
CornerReplacementSpellType cornerReplacementSpellType = (entityDef != null) ? entityDef.GetTag<CornerReplacementSpellType>(GAME_TAG.CORNER_REPLACEMENT_TYPE) : CornerReplacementSpellType.NONE;
this.m_mythicHeroTypes[choiceCallback.choiceID - 1] = cornerReplacementSpellType;
```

竞技场选牌界面（行 3393）：在英雄皮肤选择回调中读取此 tag，存储到 `m_mythicHeroTypes` 数组中以备后续加载替换资源。

#### Player.cs — OnTagChange 响应（行：1355, 1364）
```csharp
if (tag <= GAME_TAG.CORNER_REPLACEMENT_TYPE)
{
	if (tag == GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID) { ... }
	if (tag != GAME_TAG.CORNER_REPLACEMENT_TYPE) { return; }
}
```

Player 的 tag 变更处理链中（行 1355、1364），`CORNER_REPLACEMENT_TYPE` tag 变化时会触发后续的资源更新逻辑。由于此 tag 对局中不变，此响应主要用于英雄选择阶段 tag 被设置时的首次初始化。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PET_VARIANT_ID | 4037 | 同一 `CornerSpellReplacementManager` 方法中与 CORNER_REPLACEMENT_TYPE 并列读取，组合决定角落宠物类型 |

## 值语义

**类型**：枚举（`CornerReplacementSpellType`）

| 值 | 含义 |
|----|------|
| 0（NONE） | 非神话英雄——使用默认 actor/spell/music 资源 |
| 1-13 | 神话英雄类型 ID——映射到 `CornerReplacementConfig` 中的特定资源集 |

dbf 中 28 条记录的值分布：1(2)、2(2)、3(4)、4(5)、5(2)、6(2)、7(2)、8(2)、9(2)、11(2)、12(1)、13(2)。注意值 10 在 dbf 中未出现——可能为未使用的预留枚举值。

各值对应的具体英雄类型由 `CornerReplacementConfig` 配置表决定（如替换 Actor prefab、角落法术特效、配乐等）。客户端代码不直接硬编码类型名称与值的映射，而是通过 `CornerReplacementConfig.Get()` 运行时查询。
