# MAGNETIC (849)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 248 records (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 247 cards

GAME_TAG.cs 中 `MAGNETIC = 849` 和 `MODULAR = 849` 指向同一 ID——`MODULAR` 是内部名称，`MAGNETIC` 是游戏内公开关键词名称。

## 机制

MAGNETIC（磁力）是炉石的关键词能力：具有磁力的机械随从可以单独打出，也可以作为 buff 贴在场上另一个机械随从身上，将自身的攻击力、生命值和卡牌描述合并到目标随从。

此 tag 在客户端有两个用途：
1. **卡牌文本构建**：`BattlegroundsZilliaxCardTextBuilder` 通过查找 MAGNETIC tag 为酒馆战棋中的 Zilliax 模块化随从生成关键词描述文本。
2. **磁力 UI 交互**：`ZonePlay` 中的 `OnMagneticHeld`、`OnMagneticPlay`、`OnMagneticDropped` 三个方法通过 `HasTag(GAME_TAG.MAGNETIC)` 判断手中卡牌是否具有磁力，控制磁力光束特效、链接左右两侧的视觉反馈。

此 tag 在 CARD_TAG 中记录了 247 张卡牌（全部 value=1，布尔型），其中 177 条标记为 `isPowerKeywordTag`（游戏内关键词），70 条标记为 `isReferenceTag`（引用）。此外在 KEYWORD_TEXT 中有一条记录（`GLOBAL_KEYWORD_MODULAR` / `GLOBAL_KEYWORD_MODULAR_TEXT`），对应游戏内的磁力关键词本地化文本。

### 值的来源

主要来自 dbf 静态配置（CARD_TAG），卡牌设计时直接赋予。KEYWORD_TEXT 提供本地化文本键。运行时写入方在客户端代码中未出现——磁力合并逻辑由服务端处理。

### 生命周期

卡牌设计时静态赋予，对局中不会动态变化。客户端在卡牌手持/打出/放下时读取此 tag 以控制磁力 UI 交互流程。

## 代码引用

### BattlegroundsZilliaxCardTextBuilder.cs — 静态字典初始化（行：137）

Zilliax 模块化随从的关键词字典，将 minion DBID 映射到对应 GAME_TAG 用于构建卡牌描述文本。

```csharp
private readonly Dictionary<int, GAME_TAG> m_zilliaxMinionDBIDToKeywords = new Dictionary<int, GAME_TAG>
{
	{
		107909,
		GAME_TAG.TAUNT
	},
	{
		107910,
		GAME_TAG.REBORN
	},
	{
		107911,
		GAME_TAG.DIVINE_SHIELD
	},
	{
		108931,
		GAME_TAG.STEALTH
	},
	{
		109802,
		GAME_TAG.WINDFURY
	},
	{
		109811,
		GAME_TAG.MAGNETIC
	}
};
```

### ZonePlay.cs — `OnMagneticHeld()`（行：135）

手牌悬停在场上时，检查手中卡牌是否具有磁力。如有则计算可贴合的机械目标并显示磁力光束特效。

```csharp
public void OnMagneticHeld(Card heldCard)
{
	if (this.m_mousedOverSlot < 1)
	{
		return;
	}
	if (!heldCard.GetEntity().HasTag(GAME_TAG.MAGNETIC))
	{
		return;
	}
	if (heldCard.GetZone() is ZonePlay)
	{
		return;
	}
	if (this.m_magneticBeamSpellInstance == null)
	{
		this.m_magneticBeamSpellInstance = (MagneticBeamSpell)SpellManager.Get().GetSpell(this.m_MagneticBeamSpell);
	}
	// ... 后续遍历场上机械，控制 MAGNETIC_PLAY_LINKED_LEFT 等特效
```

### ZonePlay.cs — `OnMagneticPlay()`（行：223）

磁力随从打出到场上时，检查是否贴到目标机械上。

```csharp
public void OnMagneticPlay(Card playedCard, int zonePos)
{
	if (!playedCard.GetEntity().HasTag(GAME_TAG.MAGNETIC))
	{
		if (this.m_magneticBeamSpellInstance != null)
		{
			SpellUtils.ActivateDeathIfNecessary(this.m_magneticBeamSpellInstance);
		}
		return;
	}
	// ... 后续查找目标机械，激活磁力合并特效和动画
```

### ZonePlay.cs — `OnMagneticDropped()`（行：290）

磁力随从从手中拖回时，清除磁力 UI 状态。

```csharp
public void OnMagneticDropped(Card droppedCard)
{
	if (!droppedCard.GetEntity().HasTag(GAME_TAG.MAGNETIC))
	{
		return;
	}
	SpellUtils.ActivateDeathIfNecessary(this.m_magneticBeamSpellInstance);
	SpellUtils.ActivateDeathIfNecessary(droppedCard.GetActorSpell(SpellType.MAGNETIC_HAND_LINKED_RIGHT, true));
	SpellUtils.ActivateDeathIfNecessary(droppedCard.GetActorSpell(SpellType.MAGNETIC_HAND_UNLINKED, true));
	// ... 后续清除所有机械目标的磁力视觉链接
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAGNETIC_TO_RACE | 2859 | 磁力机制的子规则——限制磁力只能贴到指定种族的随从（如"磁力只能贴到机械"） |
| MODULAR | — | 同上 tag（849），GAME_TAG.cs 中 MODULAR 和 MAGNETIC 指向同一 ID |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不具有磁力 |
| 1 | 具有磁力——此随从可以单独打出，也可以作为 buff 贴在友方机械上 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 247 | 全部 value=1（布尔开启）；177 条 isPowerKeywordTag，70 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_MODULAR` → `GLOBAL_KEYWORD_MODULAR_TEXT` |
