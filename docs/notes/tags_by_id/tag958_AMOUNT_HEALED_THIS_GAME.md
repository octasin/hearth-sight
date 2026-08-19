# AMOUNT_HEALED_THIS_GAME (958)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

AMOUNT_HEALED_THIS_GAME（本局治疗量）是一个运行时累加计数器，记录玩家在本局对战中累计的治疗总量。客户端在 `Player.OnTagChanged()` 中监听此 tag 的变化，当值发生变化时触发 `UpdateHandCardPowersText(false)` 刷新手牌中受影响卡牌的效果文本——例如"如果你在本局中恢复了 X 点生命值"类的条件卡牌。

dbf 中无记录，说明此 tag 完全由服务端在运行时根据对局中的治疗事件累加写入，不属于任何卡牌的静态属性。

### 值的来源

服务端运行时累加——服务端跟踪治疗事件并更新此 tag，通过 `HistTagChange` 推送。客户端被动接收变化。

### 生命周期

对局开始时为 0，随治疗事件递增。客户端在每次值变化时通过 OnTagChanged 识别并刷新相关 UI 文本。

## 代码引用

### Player.cs — `OnTagChanged()`（行：1719）

enum_only 引用——在大型 tag 变更处理分支中，AMOUNT_HEALED_THIS_GAME 与 CURRENT_NEGATIVE_SPELLPOWER、NUM_HERO_POWER_DAMAGE_THIS_GAME 并列为需要刷新手牌文本的 tag。当这三个 tag 中任何一个变化时，代码穿透到 `UpdateHandCardPowersText(false)`。

```csharp
if (tag <= GAME_TAG.NUM_HERO_POWER_DAMAGE_THIS_GAME)
{
	if (tag != GAME_TAG.CURRENT_NEGATIVE_SPELLPOWER
		&& tag != GAME_TAG.AMOUNT_HEALED_THIS_GAME
		&& tag != GAME_TAG.NUM_HERO_POWER_DAMAGE_THIS_GAME)
	{
		return;
	}
}
// ... falls through to:
this.UpdateHandCardPowersText(false);
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_NEGATIVE_SPELLPOWER | 651 | 同一 OnTagChanged 条件分支——变化时同样触发手牌文本刷新 |
| NUM_HERO_POWER_DAMAGE_THIS_GAME | 1025 | 同一 OnTagChanged 条件分支——变化时同样触发手牌文本刷新 |
| ALL_HEALING_DOUBLE | 1058 | 治疗相关 tag——同一 OnTagChanged 方法中紧邻的条件分支，触发 `UpdateHandCardPowersText` + `UpdateHeroPowerBigCard` |

## 值语义

**类型**：数值（运行时累加计数器）

| 值 | 含义 |
|----|------|
| 0 | 本局未发生治疗 |
| >0 | 本局累计治疗量 |
