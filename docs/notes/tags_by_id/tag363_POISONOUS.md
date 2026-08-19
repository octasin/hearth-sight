# POISONOUS (363)

> **Tier 1** 🔵 | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 6 call sites
> `_query_dbf_tag.py` → 182 records (CARD_TAG 173 + KEYWORD_TEXT 1 + SUBSET_RULE 8) | `_query_card_tag.py` → 173 cards

## 机制

POISONOUS（剧毒）是炉石核心关键词之一。拥有剧毒的随从在造成伤害时，无论伤害量多少，都会直接消灭受伤的随从。即使只有 1 点攻击力的剧毒随从攻击到高血量随从，被攻击方也会被消灭。

客户端通过 `IsPoisonous()` 方法判断实体是否具有剧毒——检查 POISONOUS (363) 或 NON_KEYWORD_POISONOUS (1944)。这两种 tag 的区分在于：POISONOUS 是标准关键词（在卡牌文本中显示"剧毒"字样），NON_KEYWORD_POISONOUS 是不显示关键词文本的等效效果。

173 张卡牌在 CARD_TAG 中携带此 tag，值均为 1。其中 78 条为 isReferenceTag（引用 tag），98 条为 isPowerKeywordTag（Power 脚本关键词）。KEYWORD_TEXT 中对应关键词 `GLOBAL_KEYWORD_POISONOUS`，tooltip 顺序为 77000。另有 8 条 SUBSET_RULE 记录引用此 tag。

### 值的来源

dbf 静态配置 + 运行时 Power 脚本写入。CARD_TAG 中的 isReferenceTag 记录表示卡牌通过引用其他实体的 POISONOUS 状态获得剧毒（如 buff 赋予的效果），非 isReferenceTag 记录表示卡牌自身天生拥有剧毒。

### 生命周期

客户端在每次需要判断伤害结果时读取（IsPoisonous()），不写入此 tag。写入由服务端 Power 脚本控制。

## 代码引用

### EntityBase.cs — `IsPoisonous()`（行：272-275）
```csharp
public bool IsPoisonous()
{
	return this.HasTag(GAME_TAG.POISONOUS) || this.HasTag(GAME_TAG.NON_KEYWORD_POISONOUS);
}
```
核心判断方法——实体被认为是剧毒当且仅当拥有 POISONOUS 或 NON_KEYWORD_POISONOUS。同文件内相邻的 `IsVenomous()` 检查 VENOMOUS (2853)，是另一个独立的毁灭性关键词。

### Entity.cs — OnTagChanged 处理（行：210-233）
```csharp
else if (tag <= GAME_TAG.POISONOUS)
{
	if (tag <= GAME_TAG.PARENT_CARD)
	{
		// ... ARMOR, PARENT_CARD handling
	}
	else
	{
		if (tag == GAME_TAG.SPELLPOWER_DOUBLE)
		{
			this.SetRealTimeSpellpowerDouble(change.Value);
			return;
		}
		if (tag != GAME_TAG.POISONOUS)
		{
			return;
		}
	}
}
```
OnTagChanged 中的 switch 分支结构——POISONOUS 落在 SPELLPOWER_DOUBLE 和 POWERED_UP 之间。当 POISONOUS tag 变更时，当前代码未触发直接的客户端响应（该分支体为空），说明剧毒的实际结算逻辑在服务端。

### Entity.cs — RealTime tag 处理（行：2906）
```csharp
else if (name != GAME_TAG.POISONOUS)
{
	if (name == GAME_TAG.IMMUNE_WHILE_ATTACKING)
	{
		this.SetRealTimeIsImmuneWhileAttacking(tag.Value);
		continue;
	}
	if (name != GAME_TAG.POWERED_UP)
	{
		continue;
```
实时 tag 批量设置时对 POISONOUS 的特殊处理——跳过 POISONOUS 的实时设置流程（`name != GAME_TAG.POISONOUS`），说明 POISONOUS 不在实时同步的 tag 列表中。

### GIL_Dungeon_Boss_68h.cs — 狗头人冒险 Boss 语音（行：84-92）
```csharp
Actor actor = GameState.Get().GetOpposingSidePlayer().GetHero().GetCard().GetActor();
if (entity.HasTag(GAME_TAG.POISONOUS))
{
	string text = base.PopRandomLineWithChance(this.m_PoisonMinionLines);
	if (text != null)
	{
		yield return base.PlayLineOnlyOnce(actor, text, 2.5f);
	}
}
```
狗头人地下城冒险 Boss 68h 的特殊处理——当对手打出剧毒随从时，Boss 播放特定语音台词。

### RewindGameSpellController.cs — Rewind 效果 tag 复制列表（行：192-213）
```csharp
GAME_TAG.HEALTH,
GAME_TAG.ATK,
GAME_TAG.SILENCED,
GAME_TAG.IMMUNE,
GAME_TAG.DIVINE_SHIELD,
GAME_TAG.TAUNT,
GAME_TAG.REBORN,
GAME_TAG.DEATHRATTLE,
GAME_TAG.LIFESTEAL,
GAME_TAG.TRIGGER_VISUAL,
GAME_TAG.POISONOUS,
GAME_TAG.BATTLECRY,
GAME_TAG.SPELLPOWER,
GAME_TAG.RUSH,
...
```
Rewind（时光倒流）法术效果控制器中，POISONOUS 被列入需要复制的 tag 列表——当 Rewind 效果把随从恢复到之前状态的复制体时，剧毒属性会被同步复制。

### GAME_TAG.cs — 枚举定义（行：1143）
```csharp
POISONOUS,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 173 | 全部值为 1，布尔型；isReferenceTag=78（45% 引用）；isPowerKeywordTag=98（57%） |
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_POISONOUS`，tooltip 顺序 77000 |
| SUBSET_RULE | 8 | 子集规则引用 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NON_KEYWORD_POISONOUS | 1944 | `IsPoisonous()` 中 OR 组合——两者任一为真即视为剧毒；NON_KEYWORD 版本不在卡牌文本中显示关键词 |
| VENOMOUS | 2853 | 同文件相邻——`IsVenomous()` 检查 VENOMOUS，是另一个单次伤害消灭随从的关键词 |
| POISONOUS_INSTANT | 1528 | 推测关联——即刻生效版本的剧毒 |

## 值语义

**类型**：布尔（存在性标记）

| 值 | 含义 |
|----|------|
| 0 | 无剧毒 |
| 1 | 拥有剧毒——造成伤害时直接消灭受伤随从 |
