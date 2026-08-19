# HEROPOWER_UNLIMITED_USES (4088)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

此 tag 控制英雄技能或游戏模式按钮是否可以被多次使用。当英雄技能/游戏模式按钮被点击或提交目标时，客户端检查该实体是否有此 tag：如果没有，则将其标记为 EXHAUSTED（消耗），禁止本回合再次使用；如果有，则跳过 EXHAUSTED 设置，允许无限次使用。

该 tag 为布尔标记——存在即生效，不需要特定值。写入方未在客户端代码中，推测由服务端或 dbf 静态配置。

## 代码引用

### InputManager.cs — 英雄技能点击处理（行：3429）

```csharp
if (clickedEntity.IsHeroPower() || clickedEntity.IsGameModeButton() || (clickedEntity.IsCoinBasedHeroBuddy() && clickedEntity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_2) == 0))
{
	if (!clickedEntity.HasTag(GAME_TAG.HEROPOWER_UNLIMITED_USES))
	{
		clickedEntity.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 1);
	}
	this.PredictSpentMana(clickedEntity);
}
```

当玩家点击英雄技能、游戏模式按钮或硬币伙伴时，检查 `HEROPOWER_UNLIMITED_USES`。无此 tag 则设置 `EXHAUSTED = 1`。

### InputManager.cs — 提交目标后处理（行：4078）

```csharp
if (entity2.IsHeroPower() || entity2.IsGameModeButton())
{
	if (!entity2.HasTag(GAME_TAG.HEROPOWER_UNLIMITED_USES))
	{
		entity2.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 1);
	}
	this.PredictSpentMana(entity2);
}
```

与上一处逻辑相同，在目标选择完成后再次检查。此路径覆盖了通过目标模式使用英雄技能的场景。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXHAUSTED | 43 | 此 tag 阻止 EXHAUSTED 设置——无此 tag 时英雄技能使用后被标记为 EXHAUSTED |
| TAG_SCRIPT_DATA_ENT_2 | 2 | 在同一条件分支中与硬币伙伴（CoinBasedHeroBuddy）的检查组合使用 |

## 值语义

**类型**：布尔（数值 0/1）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 默认——英雄技能使用后会被 EXHAUSTED |
| 1 | 英雄技能可无限次使用 |

## dbf

CARD_TAG.json 中 1 条记录：cardId 118677（"Eject!"），值 = 1。该卡为英雄技能卡，通过 dbf 静态配置此 tag。
