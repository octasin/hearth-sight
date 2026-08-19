# SIGIL (1749)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 4 call sites
> `_query_dbf_tag.py` → 10 records (CARD_TAG) | `_query_card_tag.py` → 10 cards

## 机制

SIGIL 是一个关键词 tag，标记"符咒"（Sigil）卡牌。符咒是一种类似奥秘（Secret）的延迟触发法术——打出后不立即生效，触发时机（推测在己方下回合开始时）由服务端控制，客户端仅通过此 tag 判断卡牌类型。

作为布尔型标记 tag（dbf 中 10 条记录值均为 1），它的四个消费场景：

1. **法强豁免**：`Player.TotalSpellpower()` 和 `Card.ShouldShowSpellpowerHighlights()` 中，持有 SECRET 或 SIGIL tag 的实体不受法术强度加成——因为奥秘和符咒的伤害来源是卡牌本身而非玩家。
2. **身份判断**：`EntityBase.IsSigil()` 用于判断实体是否为符咒卡牌——排除酒馆法术。
3. **视觉模型选择**：在奥秘区域（SECRET zone）中，`ActorNames` 根据 SIGIL tag 选择对应的视觉预制件——与 QUEST、QUESTLINE 等并列。

符咒的触发逻辑（下回合开始时自动施放）由服务端控制，客户端代码中不包含触发时机判断——客户端仅通过 SIGIL tag 判断卡牌类型以驱动 UI 展示和法强计算。

## 代码引用

### Player.cs — `TotalSpellpower()`（行：218-224）

```csharp
public int TotalSpellpower(Entity ent, TAG_SPELL_SCHOOL spellSchool = TAG_SPELL_SCHOOL.NONE)
{
	int num = 1;
	if (ent.HasTag(GAME_TAG.SECRET) || ent.HasTag(GAME_TAG.SIGIL))
	{
		num = 0;
	}
```

法强倍率计算：实体持有 SECRET 或 SIGIL 时，法强倍率设为 0——法术强度不影响奥秘和符咒的伤害。

### Card.cs — 法强高亮显示判断（行：1324）

```csharp
return controller.TotalSpellpower(this.m_entity, spellSchool2) != 0 && ((!this.m_entity.HasTag(GAME_TAG.SECRET) && !this.m_entity.HasTag(GAME_TAG.SIGIL)) || !controller.IsSpellpowerTemporary(spellSchool2)) && ...;
```

法强高亮 UI 显示判断——如果实体持有 SECRET 或 SIGIL（且法强非临时），则不显示法强高亮。只有永久的法强来源才对符咒生效的复杂判断在这里处理（`IsSpellpowerTemporary` 例外）。

### EntityBase.cs — `IsSigil()`（行：628-631）

```csharp
public bool IsSigil()
{
	return this.HasTag(GAME_TAG.SIGIL) && !this.IsBaconSpell();
}
```

判断实体是否为符咒卡牌。排除酒馆法术——酒馆中类似符咒的效果不算作标准符咒。

### ActorNames.cs — 奥秘区域视觉模型选择（行：127-132）

```csharp
bool flag2 = entityBase.HasTag(GAME_TAG.QUEST);
bool flag3 = entityBase.HasTag(GAME_TAG.SIDE_QUEST);
bool flag4 = entityBase.HasTag(GAME_TAG.QUESTLINE);
bool flag5 = entityBase.HasTag(GAME_TAG.SIGIL);
bool flag6 = entityBase.HasTag(GAME_TAG.OBJECTIVE);
bool flag7 = entityBase.HasTag(GAME_TAG.PUZZLE);
```

在 SECRET 区域中，根据实体的关键词 tag 选择对应的视觉预制件模型。SIGIL 与 QUEST、QUESTLINE、SIDE_QUEST 等共同构成此区域的展示判断链。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SECRET | 219 | 功能对称——同样在法强计算中被豁免（不受到法强影响）。两者的法强豁免逻辑共享 |
| QUESTLINE | 1725 | 同族关键词——同在 SECRET 区域展示，共享 ActorNames 判断链 |
| QUEST | 462 | 同族关键词——普通任务 |
| SIDE_QUEST | 1192 | 同族关键词——支线任务 |
| OBJECTIVE | 2311 | 同族关键词——目标 |
| PUZZLE | 979 | 同族关键词——谜题 |

## 值语义

**类型**：布尔（关键词标记）

| 值 | 含义 |
|----|------|
| 1 | 此卡牌为符咒（Sigil）关键词 |
| 0 或未设置 | 非符咒 |

dbf 中 10 条记录全部为值 1。所有记录均标注 `isPowerKeywordTag: true`，表示这是作为关键词在卡牌模板文本中展示的 tag。
