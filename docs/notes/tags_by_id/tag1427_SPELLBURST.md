# SPELLBURST (1427)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 70 records (CARD_TAG.json, KEYWORD_TEXT.json, SUBSET_RULE.json) | `_query_card_tag.py` → 68 cards

## 机制

SPELLBURST（法术迸发）是炉石的关键词能力：具有法术迸发的随从在你施放一个法术之后触发一次效果。与 OVERKILL、FRENZY 一样，这是一次性的触发式关键词——触发后标记消失，不会再次触发。

此 tag 在客户端的消费以 `EntityBase.HasSpellburst()` 为中心：
1. **属性查询**：`HasSpellburst()` 通过 `HasTag(GAME_TAG.SPELLBURST) || HasTag(GAME_TAG.NON_KEYWORD_SPELLBURST)` 双重检查——既支持正式关键词 SPELLBURST，也支持非关键词版（可能是衍生或测试用）。
2. **法术触发类型选择**：在 `GetKeywordSpellType()` 逻辑中，SPELLBURST 可与 TRIGGER_VISUAL 组合（`TRIGGER_AND_SPELLBURST`），也可与 LIFESTEAL 组合（`LIFESTEAL_AND_SPELLBURST`），或单独触发 `SpellType.SPELLBURST`。

### 值的来源

主要来自 dbf 静态配置（CARD_TAG 中 68 张卡牌全部 value=1，全部 68 条均为 isPowerKeywordTag）。KEYWORD_TEXT 提供 `GLOBAL_KEYWORD_SPELLBURST` / `GLOBAL_KEYWORD_SPELLBURST_TEXT` 本地化文本。SUBSET_RULE 中有一条规则将其作为卡牌子集筛选条件。

### 生命周期

卡牌设计时在 dbf 中静态配置。对局中随从在法术施放后触发效果，服务端将消费此 tag 并移除（或标记为已触发）。客户端在触发选择时读取以确定显示哪个视觉特效。

## 代码引用

### EntityBase.cs — `HasSpellburst()`（行：244）

通过双重 HasTag 检查——同时支持正式关键词和非关键词版本。

```csharp
public bool HasSpellburst()
{
	return this.HasTag(GAME_TAG.SPELLBURST) || this.HasTag(GAME_TAG.NON_KEYWORD_SPELLBURST);
}
```

### EntityBase.cs — 触发类型选择（行：1363-1392）

在 `GetKeywordSpellType()` 中，SPELLBURST 与 TRIGGER_VISUAL 和 LIFESTEAL 组合判断，决定使用组合特效还是单独的 SPELLBURST 特效。

```csharp
bool flag = this.HasSpellburst();
bool flag2 = this.HasTriggerVisual() || this.HasOverheal() || this.HasEndOfTurnTrigger() || this.HasTag(GAME_TAG.FORGETFUL) || this.HasTag(GAME_TAG.STARSHIP_LAUNCH_TRIGGER);
bool flag3 = this.HasLifesteal();
if (flag && flag2)
{
	return SpellType.TRIGGER_AND_SPELLBURST;
}
if (flag3 && flag)
{
	return SpellType.LIFESTEAL_AND_SPELLBURST;
}
// ... later, if no other keyword matched:
if (flag)
{
	return SpellType.SPELLBURST;
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NON_KEYWORD_SPELLBURST | 2672 | 同一检查——`HasSpellburst()` 同时检查此 tag，作为非关键词版本的 SPELLBURST 标记 |
| OVERKILL | 923 | 同为一次性触发关键词——在 `GetKeywordSpellType()` 中与 SPELLBURST 并列 |
| FRENZY | 1637 | 同为一次性触发关键词——在 `GetKeywordSpellType()` 中与 SPELLBURST 并列 |
| INSPIRE | 403 | 同为触发类关键词——在 `GetKeywordSpellType()` 中与 SPELLBURST 并列 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不具有法术迸发 |
| 1 | 具有法术迸发——施放法术后触发一次效果 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 68 | 全部 value=1（布尔开启）；全部 68 条 isPowerKeywordTag，1 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_SPELLBURST` → `GLOBAL_KEYWORD_SPELLBURST_TEXT`，noteDesc="Spellburst" |
| SUBSET_RULE | 1 | subsetId 1460，规则类型 1，按 tagId=1427 筛选 |
