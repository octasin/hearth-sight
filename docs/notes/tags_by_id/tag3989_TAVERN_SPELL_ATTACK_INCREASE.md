# TAVERN_SPELL_ATTACK_INCREASE (3989)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

记录酒馆战棋中"酒馆法术"（Tavern Spell）为玩家随从提供的**攻击力加成**累计值。这是一个运行时累加器，值由服务端在玩家施放酒馆法术后更新。此 tag 存在于 Player 实体上。

此 tag 在两个层面影响游戏：

- **卡牌文本生成**：`BattlegroundsTavernSpellCardTextBuilder` 在构建酒馆法术的卡牌描述时，将玩家的此 tag 值与卡牌自身的 `TAG_SCRIPT_DATA_NUM_1` 相加，生成动态的攻击力加成数值。例如，卡牌基础提供 +2 攻击力，玩家已有 3 点累计 → 文本显示 +5。

- **UI 显示**：`PlayerEnchantmentWidget` 在 `TAVERN_SPELL_BUFF` 类型的附魔显示中，读取此 tag 和 `TAVERN_SPELL_HEALTH_INCREASE`，以 `+{atk}/+{health}` 格式展示当前的总加成。

- **Tooltip**：`TooltipPanelManager` 将 `BACON_TAVERN_SPELL_TOOLTIP` 的 tooltip 映射到这两个 tag，使鼠标悬停时显示详细加成信息。

- **Tag 变化监听**：`Player.OnTagChanged()` 中，此 tag 的变化触发 UI 更新和 `PlayerEnchantmentMgr` 刷新。

值的来源：此 tag 在客户端代码中仅被读取（GetTag），写入方未在客户端代码中。值由服务端在玩家施放酒馆法术后更新。

### 生命周期

对局中随玩家施放酒馆法术而递增。每次施放对应法术，服务端更新累计值，客户端在渲染卡牌文本和 UI 时读取。

## 代码引用

### BattlegroundsTavernSpellCardTextBuilder.cs（行：81, 97, 99）

```csharp
// 行 81: 决定使用哪个替代文本
if (entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE) > 0 && entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) == 0)
{
	desiredAltTextIndex = 1;
}
// ...
// 行 97: 将玩家累计值加到卡牌基础攻击力上
num += entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE);
// 行 99: 同样加到 TAG_SCRIPT_DATA_NUM_3（第二组攻击力）
num3 += entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE);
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

### Player.cs — `OnTagChanged()`（行：1393）

在该方法中，tag 3989 的变化触发 `PlayerEnchantmentMgr` 刷新当前附魔状态。

### TooltipPanelManager.cs — `GetTagsForBuffTooltip()`（行：1481）

```csharp
if (tagTooltip == GAME_TAG.BACON_TAVERN_SPELL_TOOLTIP)
{
	atkTag = GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE;
	healthTag = GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE;
}
```

将酒馆法术 tooltip 映射到此 tag 对。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAVERN_SPELL_HEALTH_INCREASE | 3990 | 配对使用——攻/血加成成对出现，共同构建 UI 文本 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 卡牌基础攻击力——与此 tag 相加得到动态攻击力 |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 第二组攻击力字段——同样与此 tag 相加 |
| BACON_TAVERN_SPELL_TOOLTIP | 4198 | Tooltip 标识——映射到此 tag 对 |

## 值语义

**类型**：数值（累计加成）

| 值 | 含义 |
|----|------|
| 0 | 无酒馆法术攻击力加成 |
| N (>0) | 累计 +N 攻击力加成 |

值由服务端管理，客户端只读。dbf 无静态记录。
