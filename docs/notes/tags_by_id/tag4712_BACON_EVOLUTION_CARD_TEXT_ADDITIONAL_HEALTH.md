# BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH (4712)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

酒馆战棋 evolution（进化）关键词卡牌描述中的额外生命值数值。与 `BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK`（4711）完全对称——前者处理攻击力，本 tag 处理生命值。

在 `BattlegroundsTavernSpellCardTextBuilder.BuildCardTextInHand()` 构建 tavern spell 卡牌文本时，从来源实体（`m_source`）读取此 tag 的值，累加到生命值占位符（`$2` 和 `$4`）上。`m_source` 是 tavern spell 的来源随从——即提供了进化效果的实体，其进化时自身的生命值会作为额外加成反映到 spell 文本中。

`num2`（$2 占位符）和 `num4`（$4 占位符）的最终值由三层累加构成：卡牌自身 static 基础生命值（`TAG_SCRIPT_DATA_NUM_2`）+ 当前玩家全局累计加血（`TAVERN_SPELL_HEALTH_INCREASE`）+ 进化来源额外生命值（本 tag）。三层独立：static 基础值由卡牌定义决定，全局加血随对局中 tavern spell 效果累积变化，进化额外值在 `m_source` 上读取。

### 值的来源

运行时在来源实体（`m_source`）上通过 GetTag 读取。客户端代码中未找到 SetTag 调用——推测由服务端 power 脚本在进化效果触发时写入来源实体。

### 生命周期

仅在构建卡牌文本时读取（购物阶段显示 tavern spell 时）。每次 `BuildCardTextInHand()` 调用时取当前值。对局中值是否变化取决于来源实体上的 tag 是否被后续 power 脚本修改——客户端无法确认。

## 代码引用

### BattlegroundsTavernSpellCardTextBuilder.cs — `BuildCardTextInHand()`（行：90-115）
```csharp
text = this.GetAlternateTextSubstring(text, desiredAltTextIndex);
int num = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
int num2 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
int num3 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3);
int num4 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_4);
if (entity != null)
{
	num += entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE);
	num2 += entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE);
	num3 += entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE);
	num4 += entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE);
}
if (this.m_source != null)
{
	num += this.m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK);
	num2 += this.m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH);
	num3 += this.m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK);
	num4 += this.m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH);
}
return TextUtils.TransformCardText(TextUtils.TryFormat(text, new object[]
{
	num,
	num2,
	num3,
	num4
}), null);
```

本 tag 在 `m_source` 上读取两次（行 105、107）——分别加到 `num2`（$2 占位符）和 `num4`（$4 占位符），对应卡牌文本的两种可能变体。攻击力 tag（4711）在相同的 `num`/`num3` 行中做对称处理。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK | 4711 | 同一代码块——攻击力 vs 生命值的对称 tag，逻辑完全一致 |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 同一累加表达式——卡牌 static 基础生命值，来自 entityDef |
| TAVERN_SPELL_HEALTH_INCREASE | 3990 | 同一累加表达式——当前玩家累计 tavern spell 加血值，来自 entity |

## 值语义

**类型**：整数（额外生命值加成值）

| 值 | 含义 |
|----|------|
| 0 | 推测：无额外生命加成，或 m_source 不存在/未设置此 tag 时 GetTag 返回默认值 0 |
| N | 额外 +N 生命值，累加到卡牌文本显示的生命值数值上 |
