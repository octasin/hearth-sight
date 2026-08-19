# NON_KEYWORD_CHARGE (3968)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记一个随从拥有类似"冲锋"（Charge）的功能性突袭能力，但**不显示冲锋关键词**。此 tag 在 `EntityBase.IsAsleep()` 方法中与 `HasCharge()` 并列检查——拥有此 tag 的随从不会被判定为"睡眠"（Asleep）状态，登场当回合即可攻击。

与标准 `CHARGE` (197) 关键词的区别：`CHARGE` 是玩家可见的关键词，会在卡牌上显示"冲锋"文本并带有视觉特效。`NON_KEYWORD_CHARGE` 提供相同的功能效果（登场即可攻击），但不触发关键词显示。这被用于那些通过其他机制（如光环、战吼、法术效果）获得突袭能力的随从，或设计上刻意不显示关键词的卡牌。

值的来源：此 tag 在客户端代码中仅被读取（HasTag），且 dbf 中无记录。写入方未在客户端代码中，推测由服务端根据游戏规则动态设置（如通过光环或战吼效果赋予）。

### 生命周期

推测在对局中由服务端动态设置和移除（如光环进入/离开、buff 应用/过期）。对局中可变。

## 代码引用

### EntityBase.cs — `IsAsleep()`（行：328）

```csharp
public bool IsAsleep()
{
	return this.HasTag(GAME_TAG.SHOW_SLEEP_ZZZ_OVERRIDE) || 
		(this.GetNumTurnsInPlay() == 0 && 
		 this.GetNumAttacksThisTurn() == 0 && 
		 !this.HasCharge() && 
		 !this.HasTag(GAME_TAG.NON_KEYWORD_CHARGE) && 
		 !this.HasRush() && 
		 !this.ReferencesAutoAttack() && 
		 !this.HasTag(GAME_TAG.UNTOUCHABLE) && 
		 !this.IsLocation() && 
		 (GameState.Get() == null || GameState.Get().GetGameEntity() == null || 
		  GameState.Get().GetBooleanGameOption(GameEntityOption.ALLOW_SLEEP_FX)) && 
		 !this.IsTitan());
}
```

"睡眠"状态的判定条件：随从登场的当回合且未攻击时，通常进入睡眠（不能攻击）。但多个条件可以豁免睡眠——其中 `NON_KEYWORD_CHARGE` 与 `CHARGE`、`RUSH`、`AutoAttack` 等并列作为豁免条件。拥有此 tag 的随从与拥有冲锋关键词的随从在攻击时机上完全相同。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CHARGE | 197 | 功能等效——均豁免睡眠状态，但 CHARGE 显示关键词 |
| RUSH | 791 | 类似豁免条件——RUSH 允许攻击随从但不能攻击英雄 |
| SHOW_SLEEP_ZZZ_OVERRIDE | 3672 | 对立效果——强制显示睡眠 ZZZ 特效，覆盖所有豁免条件 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 随从不受睡眠限制，登场当回合即可攻击 |
| 不存在（HasTag = false） | 按正常规则判定睡眠状态 |

值由服务端动态设置，dbf 无静态配置记录。
