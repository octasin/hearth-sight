# PLAYED_CTHUN_HEART (1767)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

PLAYED_CTHUN_HEART 是一个运行时标记 tag，记录克苏恩（C'Thun）"心脏"部件是否已被打出。它是克苏恩仪式系统的第四个也是最后一个部件追踪 tag，与 PLAYED_CTHUN_EYE(1764)、PLAYED_CTHUN_BODY(1765)、PLAYED_CTHUN_MAW(1766) 共同构成完整的四部件追踪组。

唯一的客户端消费在 `PositionRitualActorAction.GetNumCthunPiecesPlayed()` 中——与其余三个 tag 并行读取，计算已打出部件总数（0-4），用于确定克苏恩仪式演员的视觉位置和完整程度。

写入方未在客户端代码中——tag 值由服务端在对应部件卡牌被打出时设置。

## 代码引用

### PositionRitualActorAction.cs — `GetNumCthunPiecesPlayed()`（行：70-73）

```csharp
if (ownerEntity.GetTag(GAME_TAG.PLAYED_CTHUN_HEART) != 0)
{
	num++;
}
```

与其余三个克苏恩部件 tag 并行统计——已打出则计数 +1。

完整方法见 tag1764 文档。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYED_CTHUN_EYE | 1764 | 同系列——克苏恩"眼"部件 |
| PLAYED_CTHUN_BODY | 1765 | 同系列——克苏恩"躯干"部件 |
| PLAYED_CTHUN_MAW | 1766 | 同系列——克苏恩"巨口"部件 |

## 值语义

**类型**：布尔（运行时标记）

| 值 | 含义 |
|----|------|
| 0 | 对应部件未被打出 |
| 非零 | 对应部件已被打出 |

dbf 无记录——纯运行时 tag，值由服务端在对应部件卡牌被打出时设置。
