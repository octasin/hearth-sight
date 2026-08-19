# BACON_GLOBAL_ANOMALY_DBID (2897)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_GLOBAL_ANOMALY_DBID 存储当前酒馆战棋对局的全局异变（Anomaly）卡牌的 DBID（数据库 ID——即卡牌在 CardDbf 表中的主键，不同于 cardId 字符串）。该 tag 位于 GameEntity（对局实体）上，值为一张卡牌的 DBID。

该 tag 有两个消费场景：

1. **异变激活检测**（MulliganManager）：`GetBaconAnomaly()` 从 GameEntity 读取该 tag 值，`IsBaconAnomalyActive()` 判断值是否大于 0——用于决定是否在换牌阶段展示异变相关内容。

2. **全英雄相同检测**（TB_BaconShop）：`IsAllHeroesTheSameThisGame()` 读取该 tag 值作为 DBID，通过 `DefLoader.GetFullDef()` 加载对应卡牌的完整定义，然后检查该定义是否拥有 `BACON_ANOMALY_ALL_HEROES_ARE_THIS_DBID` tag——用于判断本局是否所有玩家使用相同英雄。

dbf 中无此 tag 的记录，值为运行时由服务端在对局初始化时写入 GameEntity。

### 值的来源

推测由服务端在对局创建时根据本局异变配置写入 GameEntity。写入方未在客户端代码中。

### 生命周期

对局开始时写入，对局中不变化。在 MulliganManager 换牌阶段和 TB_BaconShop 商店初始化时各读取一次。

## 代码引用

### MulliganManager.cs — `GetBaconAnomaly()`（行：3999-4002）

```csharp
private int GetBaconAnomaly()
{
	return GameState.Get().GetGameEntity().GetTag(GAME_TAG.BACON_GLOBAL_ANOMALY_DBID);
}
```

**消费代码**：从 GameEntity 读取异变卡牌的 DBID。与 `IsBaconAnomalyActive()` (行 3993-3996) 配合使用——当返回值 > 0 时表示有活跃异变。

### TB_BaconShop.cs — `IsAllHeroesTheSameThisGame()`（行：762-775）

```csharp
public bool IsAllHeroesTheSameThisGame()
{
	int tag = base.GetTag(GAME_TAG.BACON_GLOBAL_ANOMALY_DBID);
	if (tag == 0)
	{
		return false;
	}
	bool result;
	using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(tag))
	{
		result = fullDef.EntityDef.HasTag(GAME_TAG.BACON_ANOMALY_ALL_HEROES_ARE_THIS_DBID);
	}
	return result;
}
```

**消费代码**：将 tag 值作为 DBID 加载完整卡牌定义，检查加载的定义是否标记了"全英雄相同"异变。tag 值为 0 时直接返回 false（无异变 = 不可能是全体同英雄）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_ANOMALY_ALL_HEROES_ARE_THIS_DBID | 3208 | 通过 DBID 间接关联——`IsAllHeroesTheSameThisGame()` 加载 BACON_GLOBAL_ANOMALY_DBID 对应的卡牌定义后检查此 tag |

## 值语义

**类型**：整数（卡牌 DBID）

| 值 | 含义 |
|----|------|
| 0 | 无全局异变 |
| >0 | 当前对局异变卡牌的 DBID——通过该 DBID 可加载异变卡牌的完整定义 |
