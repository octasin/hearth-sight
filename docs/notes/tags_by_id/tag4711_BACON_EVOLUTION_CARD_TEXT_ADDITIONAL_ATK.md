# BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK (4711)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

酒馆战棋 evolution（进化）关键词卡牌描述中的额外攻击力数值。在 `BattlegroundsTavernSpellCardTextBuilder.BuildCardTextInHand()` 构建 tavern spell 卡牌文本时，从来源实体（`m_source`）读取此 tag 的值，累加到攻击力占位符（`$1` 和 `$3`）的数值上。

攻击力最终显示值由三层叠加组成：卡牌 static 基础值（`TAG_SCRIPT_DATA_NUM_1` / `TAG_SCRIPT_DATA_NUM_3`）+ 当前玩家累计加攻（`TAVERN_SPELL_ATTACK_INCREASE`）+ 进化额外加攻（本 tag）。`$1` 和 `$3` 对应卡牌文本模板的两种变体（`desiredAltTextIndex` 切换），本 tag 同时累加到两者，因此无论模板选哪种变体，进化加成都会生效。

`m_source` 的来源未在客户端可见范围内明确。值写入方未在客户端代码中找到 SetTag 调用，推测由服务端 power 脚本写入。dbf 无记录，纯运行时 tag。

### 值的来源

运行时在 `m_source` 实体上通过服务端设置，客户端仅读取。

### 生命周期

仅在构建卡牌文本时读取（购物阶段显示 tavern spell 时）。每次 `BuildCardTextInHand()` 调用时取当前值，对局中可能随进化次数累加变化。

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

两个调用点（行 104 和 106）在同一个 `m_source` 条件块内，分别累加到 `num`（占位符 `$1`）和 `num3`（占位符 `$3`），对应卡牌文本模板的两种变体。三层叠加（static 基础值 + 全局累计 + 进化额外）在 `m_source` 存在时达到最大值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH | 4712 | 同一代码块，生命值的对称 tag（累加到 `num2`/`num4`，即 `$2`/`$4` 占位符） |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 同一累加表达式——卡牌 static 基础攻击力（累加到 `num`，占位符 `$1`） |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 同一累加表达式——卡牌 static 基础攻击力（累加到 `num3`，占位符 `$3`） |
| TAVERN_SPELL_ATTACK_INCREASE | 3989 | 同一累加表达式——当前玩家累计攻击力加成（同时累加到 `num` 和 `num3`） |

代码中还有对称的生命值侧 tag（`TAG_SCRIPT_DATA_NUM_2` = 3、`TAG_SCRIPT_DATA_NUM_4` = 2919、`TAVERN_SPELL_HEALTH_INCREASE` = 3990），它们参与 `num2`/`num4` 的计算但不直接与本 tag 交互。

## 值语义

**类型**：整数（额外攻击力加成值）

| 值 | 含义 |
|----|------|
| 0 | 无额外攻击加成 |
| N (N > 0) | 进化带来额外 +N 攻击力，累加到卡牌文本显示的攻击力数值上 |
