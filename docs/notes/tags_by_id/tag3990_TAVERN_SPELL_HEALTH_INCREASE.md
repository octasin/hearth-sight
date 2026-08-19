# TAVERN_SPELL_HEALTH_INCREASE (3990)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

记录酒馆战棋中"酒馆法术"（Tavern Spell）为玩家随从提供的**生命值加成**累计值。与 `TAVERN_SPELL_ATTACK_INCREASE` (3989) 配对使用。此 tag 存在于 Player 实体上，值由服务端在玩家施放酒馆法术后更新。

此 tag 在两个层面影响游戏：

- **卡牌文本生成**：`BattlegroundsTavernSpellCardTextBuilder` 在构建酒馆法术的卡牌描述时，将玩家的此 tag 值与卡牌自身的 `TAG_SCRIPT_DATA_NUM_2` 相加，生成动态的生命值加成数值。

- **UI 显示**：`PlayerEnchantmentWidget` 在 `TAVERN_SPELL_BUFF` 类型的附魔显示中，读取此 tag 和 TAVERN_SPELL_ATTACK_INCREASE，以 `+{atk}/+{health}` 格式展示当前的总加成。

- **Tooltip**：`TooltipPanelManager` 将 `BACON_TAVERN_SPELL_TOOLTIP` 映射到此 tag 对。

- **Tag 变化监听**：`Player.OnTagChanged()` 中，此 tag 的变化触发 UI 更新。

值的来源：此 tag 在客户端代码中仅被读取（GetTag），写入方未在客户端代码中。值由服务端在玩家施放酒馆法术后更新。

### 生命周期

对局中随玩家施放酒馆法术而递增。每次施放对应法术，服务端更新累计值，客户端在渲染卡牌文本和 UI 时读取。

## 代码引用

### BattlegroundsTavernSpellCardTextBuilder.cs（行：85, 98, 100）

```csharp
// 行 85: 决定使用哪个替代文本（attack 未触发且 health > 0 时）
else if (entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE) > 0 && entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2) == 0)
{
	desiredAltTextIndex = 1;
}
// ...
// 行 98: 将玩家累计值加到卡牌基础生命值上
num2 += entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE);
// 行 100: 同样加到 TAG_SCRIPT_DATA_NUM_4（第二组生命值）
num4 += entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE);
```

### PlayerEnchantmentWidget.cs — `TAVERN_SPELL_BUFF` 显示（行：80-82）

```csharp
case PlayerEnchantmentType.TAVERN_SPELL_BUFF:
{
	int tag = this.m_player.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE);
	int tag2 = this.m_player.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE);
	this.m_textMesh.Text = string.Format("+{0}/+{1}", tag, tag2);
}
```

### Player.cs — `OnTagChanged()`（行：1387）

在该方法中，tag 3990 的变化触发 `PlayerEnchantmentMgr` 刷新当前附魔状态。

### TooltipPanelManager.cs — `GetTagsForBuffTooltip()`（行：1482）

```csharp
if (tagTooltip == GAME_TAG.BACON_TAVERN_SPELL_TOOLTIP)
{
	atkTag = GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE;
	healthTag = GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE;
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAVERN_SPELL_ATTACK_INCREASE | 3989 | 配对使用——攻/血加成成对出现 |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 卡牌基础生命值——与此 tag 相加得到动态生命值 |
| TAG_SCRIPT_DATA_NUM_4 | 2919 | 第二组生命值字段——同样与此 tag 相加 |
| BACON_TAVERN_SPELL_TOOLTIP | 4198 | Tooltip 标识——映射到此 tag 对 |

## 值语义

**类型**：数值（累计加成）

| 值 | 含义 |
|----|------|
| 0 | 无酒馆法术生命值加成 |
| N (>0) | 累计 +N 生命值加成 |

值由服务端管理，客户端只读。dbf 无静态记录。
