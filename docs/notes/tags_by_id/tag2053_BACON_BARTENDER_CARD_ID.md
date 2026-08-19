# BACON_BARTENDER_CARD_ID (2053)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> **🔵 客户端可验证**（GetTag 存在）
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

此 tag 存储酒馆战棋（Battlegrounds）酒保（Bartender，即酒馆老板 Bob）的卡牌数据库 ID（Card DBID），设置于游戏实体（GameEntity）上。

客户端的唯一消费方在 `TB_BaconShop` 中：通过 `GameState.Get().GetGameEntity().GetTag(GAME_TAG.BACON_BARTENDER_CARD_ID)` 读取酒保的 Card DBID，然后通过 `GameUtils.TranslateDbIdToCardId()` 转换为 Card ID 字符串。推测此 Card ID 用于加载酒保的视觉效果和语音。

此 tag 无 dbf 记录，是纯运行时 tag。写入方未在客户端代码中——推测由服务端根据玩家选择的酒保皮肤在对局开始时设置。

## 代码引用

### TB_BaconShop.cs — 获取酒保 Card ID（行：193-206）
```csharp
		GameState gameState = GameState.Get();
		int? num;
		if (gameState == null)
		{
			num = null;
		}
		else
		{
			GameEntity gameEntity = gameState.GetGameEntity();
			num = ((gameEntity != null) ? new int?(gameEntity.GetTag(GAME_TAG.BACON_BARTENDER_CARD_ID)) : null);
		}
		int? num2 = num;
		return GameUtils.TranslateDbIdToCardId(num2.GetValueOrDefault(), false);
```
从游戏实体读取酒保的 Card DBID，转换为 Card ID 字符串返回。

### GAME_TAG.cs — 枚举定义（行：1897）
```csharp
	BACON_BARTENDER_CARD_ID = 2053,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SKIN | 2038 | 同系统——英雄皮肤标记，酒保皮肤是 Battlegrounds 皮肤的另一个类别 |
| BACON_BOB_SKIN | 2049 | 同系统——鲍勃皮肤，推测与此 tag 共同使用以确定酒保外观 |

## 值语义

**类型**：数值（database ID 引用）

此 tag 的值是酒保卡牌的 Card DBID（整数），通过 `TranslateDbIdToCardId()` 转换为 Card ID。值由服务端设置，客户端仅读取。
