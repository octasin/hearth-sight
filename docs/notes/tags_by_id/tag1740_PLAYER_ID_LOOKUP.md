# PLAYER_ID_LOOKUP (1740)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

PLAYER_ID_LOOKUP 是 PLAYER_ID 的备用查找 tag。在发现/选择卡牌（Discover/Choice）界面中，当实体的 PLAYER_ID 为 0（未设置或无效）时，客户端回退读取 PLAYER_ID_LOOKUP 来获取应该显示的玩家 ID。

唯一消费点在 `ChoiceCardMgr` 的选择卡牌名称显示逻辑中：
1. 首先尝试读取 PLAYER_ID
2. 如果为 0，改用 PLAYER_ID_LOOKUP
3. 用获取到的玩家 ID 调用 `GetBestNameForPlayer()` 显示对应玩家名称

这是一个纯客户端的弹性读取策略——不涉及任何写入或服务端逻辑。写入方未在客户端代码中，推测由服务端在特定条件下设置。

## 代码引用

### ChoiceCardMgr.cs — 选择卡牌名称显示（行：966-975）

```csharp
case CHOICE_NAME_DISPLAY.PLAYER:
{
	int tag = entity.GetTag(GAME_TAG.PLAYER_ID);
	if (tag == 0)
	{
		tag = entity.GetTag(GAME_TAG.PLAYER_ID_LOOKUP);
	}
	actor.SetNameText(GameState.Get().GetGameEntity().GetBestNameForPlayer(tag));
	actor.SetNameTextActive(true);
	return;
}
```

当需要以"玩家名称"模式显示选择卡牌时，先读 PLAYER_ID，为 0 则回退读 PLAYER_ID_LOOKUP。将结果传给 `GetBestNameForPlayer` 获取并设置名称文本。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | 优先读取——PLAYER_ID 有效时直接使用，为 0 时回退到 PLAYER_ID_LOOKUP。两者值均为玩家 ID，但 PLAYER_ID_LOOKUP 作为备用来源的具体触发条件（何时 PLAYER_ID 为 0 而 PLAYER_ID_LOOKUP 有值）未在客户端代码中暴露 |

## 值语义

**类型**：数值（玩家 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 未设置（此时应从 PLAYER_ID 读取） |
| 非零 | 应显示的玩家 ID |

dbf 无记录——纯运行时 tag，值由服务端下发。
