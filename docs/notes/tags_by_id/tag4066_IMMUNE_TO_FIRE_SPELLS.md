# IMMUNE_TO_FIRE_SPELLS (4066)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记一个随从对火焰法术免疫。在 `ZonePlay` 中，当有火焰法术施放或放置到战场时，遍历场上所有随从，如果随从拥有此 tag 且尚未拥有通用 `IMMUNE` tag，则为该随从激活免疫视觉特效（`SpellType.IMMUNE`）。

需要注意的是，此 tag 仅触发**视觉特效**（免疫光环），不直接改变随从是否受到火焰法术伤害的游戏逻辑——后者由服务端根据同样的 tag 判定。客户端的责任是确保 UI 及时反映免疫状态。

在两个时机触发：火焰法术被放置到 Zone（`OnFireSpellPlaced`）和火焰法术从 Zone 中移除/掉落（`OnFireSpellDropped`）。

值的来源：此 tag 在客户端代码中仅被读取（HasTag），且 dbf 中无记录。值由服务端设置。

## 代码引用

### ZonePlay.cs — `OnFireSpellPlaced()`（行：92-99）

```csharp
for (int i = 0; i < this.m_cards.Count; i++)
{
	Card card = this.m_cards[i];
	Entity entity2 = card.GetEntity();
	if (entity2.HasTag(GAME_TAG.IMMUNE_TO_FIRE_SPELLS) && !entity2.HasTag(GAME_TAG.IMMUNE))
	{
		card.GetActor().ActivateSpellBirthState(SpellType.IMMUNE);
	}
}
```

### ZonePlay.cs — `OnFireSpellDropped()`（行：117-121）

```csharp
for (int i = 0; i < this.m_cards.Count; i++)
{
	Card card = this.m_cards[i];
	Entity entity2 = card.GetEntity();
	if (entity2.HasTag(GAME_TAG.IMMUNE_TO_FIRE_SPELLS) && !entity2.HasTag(GAME_TAG.IMMUNE))
```

两个方法模式相同：遍历场上卡牌，对拥有此 tag 且无通用 IMMUNE 的随从激活免疫特效。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMUNE | - | 通用免疫——已拥有通用免疫的随从不重复触发此 tag 的特效 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在 | 随从免疫火焰法术，火焰法术在场时显示免疫视觉特效 |
| 不存在 | 无火焰免疫 |

dbf 无静态配置记录。
