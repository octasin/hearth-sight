# USE_LEADERBOARD_AS_SPAWN_ORIGIN (1628)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

控制卡牌在生成到手中时，是否使用酒馆战棋玩家排行榜（leaderboard）位置作为视觉效果起始点，而非卡牌自身的位置。SpawnToHandSpell 处理"生成到手中"的视觉效果——当卡牌通过效果从其他区域移动到手中时触发。

`SpawnToHandSpell.cs` 的 `GetFallbackOriginPosition()` 方法在计算生成特效的起始位置时检查此 tag。如果实体拥有此 tag 且 `PlayerLeaderboardManager` 存在（非酒馆战棋模式时该管理器可能为空），则使用排行榜中对应玩家的牌格（tile）位置作为起始点；若找不到特定玩家牌格，则回退到排行榜的整体位置。如果实体没有此 tag 或排行榜管理器不存在，使用卡牌自身的 `transform.position` 作为起始点。

### 值的来源

此 tag 无 dbf 记录。推测由服务端在特定场景下运行时设置。写入方未在客户端代码中。

### 生命周期

推测在对局中由服务端动态控制。客户端仅读取，不修改。

## 代码引用

### SpawnToHandSpell.cs — `GetFallbackOriginPosition()`（行：233-246）

```csharp
protected Vector3 GetFallbackOriginPosition()
{
    Card component = base.GetSource().GetComponent<Card>();
    if (!component.GetEntity().HasTag(GAME_TAG.USE_LEADERBOARD_AS_SPAWN_ORIGIN)
        || !(PlayerLeaderboardManager.Get() != null))
    {
        return base.transform.position;
    }
    PlayerLeaderboardCard tileForPlayerId = PlayerLeaderboardManager.Get().GetTileForPlayerId(
        component.GetEntity().GetTag(GAME_TAG.PLAYER_ID));
    if (tileForPlayerId != null)
    {
        return tileForPlayerId.m_tileActor.transform.position;
    }
    return PlayerLeaderboardManager.Get().transform.position;
}
```

当拥有此 tag 时，生成起始位置使用排行榜中对应玩家的牌格位置；没有此 tag 时使用卡牌自身位置。PLAYER_ID 用于查找具体玩家的排行榜牌格。

### GAME_TAG.cs — 枚举定义（行：707）

```csharp
USE_LEADERBOARD_AS_SPAWN_ORIGIN = 1628,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | GetFallbackOriginPosition() 中通过 PLAYER_ID 查找特定玩家的排行榜牌格 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 使用排行榜位置作为入手生成起始点 |
| 0 / 未设置 | 使用卡牌自身位置作为生成起始点 |

dbf 无记录——推测为纯运行时 tag。
