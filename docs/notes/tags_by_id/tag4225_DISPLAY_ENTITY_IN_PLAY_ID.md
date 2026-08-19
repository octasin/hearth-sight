# DISPLAY_ENTITY_IN_PLAY_ID (4225)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储一个实体 ID，用于在鼠标悬停（mouse-over）时显示另一个实体的大卡信息。当玩家将鼠标悬停在一个位于 PLAY 或 SECRET 区域的实体上时，`GameEntity.GetExtraMouseOverBigCardEntity()` 读取该实体的 `DISPLAY_ENTITY_IN_PLAY_ID`，然后用这个 ID 查找另一个实体，返回它作为"额外的大卡显示实体"。

这使得一个实体可以"代理"显示另一个实体的完整卡牌信息——例如，一个 token 随从可以配置此 tag 指向生成它的原始卡牌，使玩家悬停时看到原始卡牌的大卡详情。

写入方未在客户端代码中。推测由服务端或 power 脚本在实体生成时设置。

## 代码引用

### GameEntity.cs — `GetExtraMouseOverBigCardEntity()`（行：1527）

```csharp
public virtual Entity GetExtraMouseOverBigCardEntity(Entity source)
{
	if (source == null || (source.GetTag<TAG_ZONE>(GAME_TAG.ZONE) != TAG_ZONE.PLAY && source.GetTag<TAG_ZONE>(GAME_TAG.ZONE) != TAG_ZONE.SECRET))
	{
		return null;
	}
	int tag = source.GetTag(GAME_TAG.DISPLAY_ENTITY_IN_PLAY_ID);
	Entity result = null;
	GameState gameState = GameState.Get();
	if (gameState != null)
	{
		result = gameState.GetEntity(tag);
	}
	return result;
}
```

前置条件：源实体必须存在于 PLAY 或 SECRET 区域。读取 `DISPLAY_ENTITY_IN_PLAY_ID` 的值作为目标实体 ID，通过 `GameState.GetEntity(tag)` 查找该实体。返回的实体被用于渲染鼠标悬停时的大卡显示（big card tooltip）。

## 关联 tag

无明确关联 tag。此 tag 的功能独立——仅作为实体 ID 引用桥接。

## 值语义

**类型**：数值（实体 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无额外显示实体——鼠标悬停时使用源实体自身的大卡信息 |
| >0 | 指向另一个实体的 ID——鼠标悬停时显示该目标实体的大卡信息 |

## dbf

无 dbf 记录——纯运行时 tag，由服务端或 power 脚本动态设置。
