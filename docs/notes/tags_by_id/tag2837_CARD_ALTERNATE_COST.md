# CARD_ALTERNATE_COST (2837)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 5 files, 11 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards
>
> 🔵 客户端可验证（GetTag + HasTag 存在）

## 机制

CARD_ALTERNATE_COST 是炉石传说的"替代费用"系统 tag。值为 `TAG_CARD_ALTERNATE_COST` 枚举，定义卡牌使用何种非标准资源作为费用。这是游戏核心系统 tag，在多子系统中有消费。

已知的替代费用类型（从客户端代码推断）：
- `MANA`：标准法力水晶费用（默认值）
- `HEALTH`：消耗生命值
- `ARMOR`：消耗护甲
- `CORPSES`：消耗尸体
- `ALT_TAVERN_COIN`：消耗酒馆铸币（酒馆战棋专属）
- `OPPONENTS_HEALTH`：消耗对手生命值

客户端在 5 个文件、11 个位置消费此 tag，按子系统分为以下消费角色：

### 1. 费用文本渲染（Actor.cs）

- **费用隐藏判断**：在 `ShouldHideCost()` 中，检查 `tag == 5`（ALT_TAVERN_COIN）且不在手牌中时，保持费用显示（覆盖默认隐藏逻辑）。
- **酒馆铸币对象控制**：在 Actor 激活/更新时，如果 `HasTag(CARD_ALTERNATE_COST)` 为 true，隐藏酒馆铸币图标（因为替代费用有自己的图标显示）。
- **替代费用法术特效**：在 `ActivateAlternateCost()` 中，读取当前枚举值，触发对应的费用类型法术特效（如 ALT_TAVERN_COIN 的铸币特效）。

### 2. 卡牌可玩性检查（Card.cs）

- **法力消耗提议**：在手牌中，如果 `GetTag<TAG_CARD_ALTERNATE_COST>() != MANA`，跳过正常的法力水晶消耗提议——因为替代费用不使用法力水晶。
- **血液消耗 health 检查**：卡牌释放时，如果 `GetTag<TAG_CARD_ALTERNATE_COST>() == HEALTH`，不执行血液消耗相关的资源扣除。

### 3. 实时状态追踪（Entity.cs）

- **tag 变更回调**：当此 tag 值变更时（两处 OnTagChanged 分支），根据新值更新四个实时布尔状态——`SetRealTimeCardCostsHealth`、`SetRealTimeCardCostsArmor`、`SetRealTimeCardCostsCorpses`、`SetRealTimeCardCostsAltTavernCoin`。

### 4. 属性访问器（EntityBase.cs）

- **GetAlternateCost()**：提供类型安全的枚举强转访问器 `GetTag<TAG_CARD_ALTERNATE_COST>()`。

### 5. 错误提示（PlayErrors.cs）

- **REQ_ENOUGH_MANA 错误表情**：当费用不足时，如果替代费用不是 MANA，使用通用 ERROR_PLAY 表情而非 ERROR_NEED_MANA。
- **REQ_ENOUGH_MANA 错误文本**：根据替代费用类型返回对应的资源不足提示文本（HEALTH → "生命值不足"、ARMOR → "护甲不足"、CORPSES → "尸体不足"、ALT_TAVERN_COIN → "铸币不足"）。

dbf 仅 2 条 CARD_TAG 记录。写入方推测在服务端（卡牌 design 中静态配置 + 部分运行时修改），客户端大量只读。

## 代码引用

### EntityBase.cs — GetAlternateCost 属性访问器（行: 1307-1309）

```csharp
		public TAG_CARD_ALTERNATE_COST GetAlternateCost()
		{
			return this.GetTag<TAG_CARD_ALTERNATE_COST>(GAME_TAG.CARD_ALTERNATE_COST);
		}
```

类型安全的枚举强转访问器，作为其他消费代码的基础调用。

### Entity.cs — OnTagChanged，第一处（行: 395-410）

```csharp
				if (tag == GAME_TAG.TITAN)
				{
					this.SetRealTimeIsTitan(change.Value);
					return;
				}
				if (tag != GAME_TAG.CARD_ALTERNATE_COST)
				{
					return;
				}
				TAG_CARD_ALTERNATE_COST value = (TAG_CARD_ALTERNATE_COST)change.Value;
				this.SetRealTimeCardCostsHealth(value == TAG_CARD_ALTERNATE_COST.HEALTH || value == TAG_CARD_ALTERNATE_COST.OPPONENTS_HEALTH);
				this.SetRealTimeCardCostsArmor(value == TAG_CARD_ALTERNATE_COST.ARMOR);
				this.SetRealTimeCardCostsCorpses(value == TAG_CARD_ALTERNATE_COST.CORPSES);
				this.SetRealTimeCardCostsAltTavernCoin(value == TAG_CARD_ALTERNATE_COST.ALT_TAVERN_COIN);
				return;
```

tag 变更回调——根据枚举值设置四个实时布尔标记，用于 UI 层判断当前费用类型。

### Entity.cs — OnTagChanged，第二处（行: 2960-2969）

```csharp
				else if (name <= GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT)
				{
					if (name == GAME_TAG.CARD_ALTERNATE_COST)
					{
						TAG_CARD_ALTERNATE_COST value = (TAG_CARD_ALTERNATE_COST)tag.Value;
						this.SetRealTimeCardCostsHealth(value == TAG_CARD_ALTERNATE_COST.HEALTH || value == TAG_CARD_ALTERNATE_COST.OPPONENTS_HEALTH);
						this.SetRealTimeCardCostsArmor(value == TAG_CARD_ALTERNATE_COST.ARMOR);
						this.SetRealTimeCardCostsCorpses(value == TAG_CARD_ALTERNATE_COST.CORPSES);
						this.SetRealTimeCardCostsAltTavernCoin(value == TAG_CARD_ALTERNATE_COST.ALT_TAVERN_COIN);
						continue;
					}
```

另一处 OnTagChanged 分支，逻辑与第一处完全相同——独立的 tag 变更路由路径中重复此处理。

### Actor.cs — ShouldHideCost，费用显示判断（行: 3566-3573）

```csharp
		private bool ShouldHideCost(Entity entity)
		{
			bool flag = GameMgr.Get().IsBattlegrounds();
			GameEntity gameEntity = (GameState.Get() == null) ? null : GameState.Get().GetGameEntity();
			bool flag2 = flag && entity.IsMinion() && gameEntity != null && gameEntity.IsInBattlegroundsShopPhase() && entity.HasTag(GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST) && entity.GetControllerSide() != Player.Side.FRIENDLY && (entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST) || entity.HasTag(GAME_TAG.BACON_REDUCE_BUY_COST));
			bool flag3 = entity.GetTag(GAME_TAG.CARD_ALTERNATE_COST) == 5 && entity.GetZone() != TAG_ZONE.HAND;
			return this.HasHideStats(this.m_entity) || this.m_entity.HasTag(GAME_TAG.HIDE_COST) || this.m_showCostOverride == -1 || (this.m_showCostOverride != 1 && !flag3 && ((!entity.IsBaconSpell() && !flag2 && this.UseTechLevelManaGem(false)) || (entity.IsBaconSpell() && entity.GetControllerSide() == Player.Side.FRIENDLY)));
		}
```

替代费用为 ALT_TAVERN_COIN (5) 且不在手牌中时，`flag3` 为 true——覆盖默认隐藏逻辑，保持费用显示。

### Actor.cs — 酒馆铸币对象隐藏（行: 4868-4877）

```csharp
			if (this.m_baconCoinObject != null)
			{
				bool flag5 = (this.m_entity != null && this.m_entity.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY)) || (this.m_entityDef != null && this.m_entityDef.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY));
				bool flag6 = this.m_entity != null && this.m_entity.HasTag(GAME_TAG.CARD_ALTERNATE_COST);
				bool flag7 = (this.m_entity != null && this.m_entity.IsBaconSpell()) || (this.m_entityDef != null && this.m_entityDef.IsBaconSpell());
				bool flag8 = (this.m_entity != null && this.m_entity.IsMinion()) || (this.m_entityDef != null && this.m_entityDef.IsMinion());
				// ...
				this.m_baconCoinObject.SetActive(!flag5 && !flag6 && (flag7 || ...));
```

如果有任何替代费用（flag6），隐藏默认酒馆铸币对象——替代费用使用独立图标。

### Actor.cs — ActivateAlternateCost，替代费用法术特效（行: 7147-7158）

```csharp
		public void ActivateAlternateCost()
		{
			TAG_CARD_ALTERNATE_COST tag = this.GetEntity().GetTag<TAG_CARD_ALTERNATE_COST>(GAME_TAG.CARD_ALTERNATE_COST);
			TAG_ZONE tag2 = this.GetEntity().GetTag<TAG_ZONE>(GAME_TAG.ZONE);
			if (this.m_lastCardAlternateCostType == tag && this.m_lastCardAlternateCostZone == tag2)
			{
				return;
			}
			SpellType spellTypeFromAlternateCostType = this.GetSpellTypeFromAlternateCostType(this.m_lastCardAlternateCostType);
			this.ActivateSpellDeathState(spellTypeFromAlternateCostType);
			this.m_lastCardAlternateCostType = tag;
			this.m_lastCardAlternateCostZone = tag2;
```

费用类型变更时触发上一类型的"死亡"特效，更新当前类型缓存。

### Card.cs — 法力消耗提议中断（行: 1207-1225）

```csharp
			bool flag = this.m_entity.GetZone() == TAG_ZONE.HAND;
			bool flag2 = this.m_entity.IsCardButton();
			if (!flag && !flag2)
			{
				return;
			}
			if (!GameState.Get().IsValidOption(this.m_entity, null))
			{
				return;
			}
			if (this.m_entity.GetTag<TAG_CARD_ALTERNATE_COST>(GAME_TAG.CARD_ALTERNATE_COST) != TAG_CARD_ALTERNATE_COST.MANA)
			{
				return;
			}
			// ...
			player.ProposeManaCrystalUsage(this.m_entity);
```

如果替代费用不是 MANA，跳过法力水晶消耗提议——替代费用不用法力水晶。

### Card.cs — 血液消耗检查跳过（行: 3754-3765）

```csharp
		{
			if (this.GetZone() is ZoneBattlegroundQuestReward || this.GetZone() is ZoneBattlegroundTrinket)
			{
				return false;
			}
			// ...
			global::Entity entity = this.GetEntity();
			return entity == null || entity == null || entity.GetTag<TAG_CARD_ALTERNATE_COST>(GAME_TAG.CARD_ALTERNATE_COST) != TAG_CARD_ALTERNATE_COST.HEALTH;
		}
```

如果替代费用是 HEALTH，此方法返回 false——跳过默认的血液消耗检查（替代费用的 health 扣除有其他路径处理）。

### PlayErrors.cs — REQ_ENOUGH_MANA 错误表情（行: 155-167）

```csharp
				case PlayErrors.ErrorType.REQ_ENOUGH_MANA:
				{
					EmoteType emoteType = EmoteType.ERROR_NEED_MANA;
					if (errorSource.GetTag<TAG_CARD_ALTERNATE_COST>(GAME_TAG.CARD_ALTERNATE_COST) != TAG_CARD_ALTERNATE_COST.MANA)
					{
						emoteType = EmoteType.ERROR_PLAY;
					}
					Card heroCard5 = GameState.Get().GetFriendlySidePlayer().GetHeroCard();
					// ...
					heroCard5.PlayEmote(emoteType);
```

当费用不足且替代费用不是 MANA 时，使用通用 ERROR_PLAY 表情代替 ERROR_NEED_MANA。

### PlayErrors.cs — REQ_ENOUGH_MANA 错误文本（行: 414-437）

```csharp
				case PlayErrors.ErrorType.REQ_ENOUGH_MANA:
				{
					TAG_CARD_ALTERNATE_COST tag = errorSource.GetTag<TAG_CARD_ALTERNATE_COST>(GAME_TAG.CARD_ALTERNATE_COST);
					if (tag == TAG_CARD_ALTERNATE_COST.HEALTH || errorSource.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY))
					{
						return GameStrings.Get("GAMEPLAY_PlayErrors_REQ_ENOUGH_HEALTH");
					}
					if (tag == TAG_CARD_ALTERNATE_COST.ARMOR)
					{
						return GameStrings.Get("GAMEPLAY_PlayErrors_REQ_ENOUGH_ARMOR");
					}
					if (tag == TAG_CARD_ALTERNATE_COST.CORPSES)
					{
						return GameStrings.Get("GAMEPLAY_PlayErrors_REQ_MINIMUM_CORPSES");
					}
					if (tag == TAG_CARD_ALTERNATE_COST.ALT_TAVERN_COIN)
					{
						return GameStrings.Get("GAMEPLAY_PlayErrors_REQ_MINIMUM_ALT_TAVERN_COIN");
					}
```

根据替代费用类型返回对应的资源不足错误提示字符串。

### GAME_TAG.cs — 枚举定义（行: 1309）

```csharp
		CARD_ALTERNATE_COST = 2837,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | cardId=117434 (值=3→CORPSES), cardId=121011 (值=1→MANA); isReferenceTag: 0 |

仅 2 条 CARD_TAG 记录，全量来自 CARD_TAG。值 1=MANA, 3=CORPSES（推测枚举值 1=MANA, 2=HEALTH, 3=CORPSES, 4=ARMOR, 5=ALT_TAVERN_COIN）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_COST | 684 | ShouldHideCost 中的并列条件——与替代费用共同决定费用显示 |
| BACON_OVERRIDE_BG_COST | 2437 | ShouldHideCost 中 flag2 的条件——酒馆战棋费用覆盖 |
| BACON_COSTS_HEALTH_TO_BUY | 2911 | PlayErrors 中与 HEALTH 替代费用并列检查——共同触发生命值不足提示 |
| BACON_REDUCE_BUY_COST | 2438 | ShouldHideCost 中 flag2 的条件——酒馆战棋减费 tag |

## 值语义

**类型**：TAG_CARD_ALTERNATE_COST 枚举（整数）

| 值 | 枚举名 | 含义 |
|----|--------|------|
| 1 | MANA | 标准法力水晶费用（默认） |
| 2 | HEALTH | 消耗生命值 |
| 3 | CORPSES | 消耗尸体 |
| 4 | ARMOR | 消耗护甲 |
| 5 | ALT_TAVERN_COIN | 消耗酒馆铸币（酒馆战棋） |
| — | OPPONENTS_HEALTH | 消耗对手生命值（实体实时状态中有引用，枚举值未在客户端代码中显式出现） |

写入方推测在服务端（卡牌设计阶段静态配置 + 部分运行时修改），客户端大量只读消费。
