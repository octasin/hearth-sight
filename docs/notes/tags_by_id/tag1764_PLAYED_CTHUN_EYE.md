# PLAYED_CTHUN_EYE (1764)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

PLAYED_CTHUN_EYE 是一个运行时标记 tag，记录克苏恩（C'Thun）"眼"部件是否已被打出。它是克苏恩仪式（Ritual）系统的四个部件追踪 tag 之一，与 PLAYED_CTHUN_BODY、PLAYED_CTHUN_MAW、PLAYED_CTHUN_HEART 共同构成一个计数器。

唯一消费点在 `PositionRitualActorAction.GetNumCthunPiecesPlayed()`（PlayMaker 动作）中：函数依次读取四个 tag，每个非零值计数 +1，最终返回已打出的部件总数。这个计数用于确定仪式演员（ritual actor）的位置——已打出的部件数越多，克苏恩的视觉呈现越完整。

写入方未在客户端代码中——tag 值由服务端在对应部件卡牌被打出时设置。

## 代码引用

### PositionRitualActorAction.cs — `GetNumCthunPiecesPlayed()`（行：50-75）

```csharp
protected int GetNumCthunPiecesPlayed()
{
	Entity ownerEntity = this.GetOwnerEntity();
	if (ownerEntity == null)
	{
		return 0;
	}
	int num = 0;
	if (ownerEntity.GetTag(GAME_TAG.PLAYED_CTHUN_EYE) != 0)
	{
		num++;
	}
	if (ownerEntity.GetTag(GAME_TAG.PLAYED_CTHUN_BODY) != 0)
	{
		num++;
	}
	if (ownerEntity.GetTag(GAME_TAG.PLAYED_CTHUN_MAW) != 0)
	{
		num++;
	}
	if (ownerEntity.GetTag(GAME_TAG.PLAYED_CTHUN_HEART) != 0)
	{
		num++;
	}
	return num;
}
```

统计四个克苏恩部件 tag 中非零值的数量，返回已打出的部件数。用于确定仪式视觉效果的完整程度。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYED_CTHUN_BODY | 1765 | 同系列——克苏恩"躯干"部件 |
| PLAYED_CTHUN_MAW | 1766 | 同系列——克苏恩"巨口"部件 |
| PLAYED_CTHUN_HEART | 1767 | 同系列——克苏恩"心脏"部件（四个部件中的最后一个） |

## 值语义

**类型**：布尔（运行时标记）

| 值 | 含义 |
|----|------|
| 0 | 对应部件未被打出 |
| 非零 | 对应部件已被打出 |

dbf 无记录——纯运行时 tag，值由服务端在对应部件卡牌被打出时设置。
