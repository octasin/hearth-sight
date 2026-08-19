# BACON_MAX_LEADERBOARD_ARMOR (2867)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_MAX_LEADERBOARD_ARMOR 存储酒馆战棋中英雄护甲值的最大值（显示上限），用于排行榜面板的护甲条刻度——即排行榜上护甲条的显示天花板，而非某个具体英雄的护甲值。

该 tag 从 GameEntity（对局实体）上读取。在 `PlayerLeaderboardManager.GetBattlegroundsLeaderboardMaxArmor()` 中，直接通过 `GetTag(GAME_TAG.BACON_MAX_LEADERBOARD_ARMOR)` 获取该值并返回，用于排行榜 UI 的护甲显示逻辑。

方法返回类型为 `int`，从代码确定值类型为整数。dbf 中无此 tag 的记录（`_query_card_tag.py` 返回 0 条，`_query_dbf_tag.py` 返回 0 条），说明此 tag 的值不是卡牌静态配置的——它是运行时由对局实体携带的数据字段。

### 值的来源

从名称和上下文推断，此值可能由服务端在对局初始化时根据英雄选择写入 GameEntity，或由酒馆战棋特定的 GameEntity 脚本设置。写入方未在客户端代码中。

### 生命周期

在 `GetBattlegroundsLeaderboardMaxArmor()` 中读取，每次排行榜 UI 需要展示护甲上限时调用。从名称中的 "MAX" 推断，此值可能是对局内的固定上限（不随回合变化）。写入方未在客户端代码中，推测由服务端在对局初始化时设置。

## 代码引用

### PlayerLeaderboardManager.cs — `GetBattlegroundsLeaderboardMaxArmor()`（行：1086-1097）

```csharp
public int GetBattlegroundsLeaderboardMaxArmor()
{
	if (GameState.Get() == null)
	{
		return 0;
	}
	if (GameState.Get().GetGameEntity() == null)
	{
		return 0;
	}
	return GameState.Get().GetGameEntity().GetTag(GAME_TAG.BACON_MAX_LEADERBOARD_ARMOR);
}
```

**消费代码**：从 GameEntity 读取 tag 值并返回。有防御性 null 检查：GameState 和 GameEntity 为空时返回 0。读取对象是 GameEntity 而非具体英雄卡牌，说明这是对局级别的属性。

## 关联 tag

GAME_TAG.cs 中无其他 BACON.*ARMOR 相关 tag——BACON_MAX_LEADERBOARD_ARMOR 是酒馆战棋护甲显示的唯一客户端可见 tag。无明确关联 tag。

## 值语义

**类型**：整数（方法返回类型为 `int`）

表示排行榜护甲显示的刻度上限值。具体值域取决于服务端配置——客户端仅读取并用于排行榜 UI 展示。
