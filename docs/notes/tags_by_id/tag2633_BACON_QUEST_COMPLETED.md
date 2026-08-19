# BACON_QUEST_COMPLETED (2633)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🟡 部分可见

## 机制

BACON_QUEST_COMPLETED 是酒馆战棋（Battlegrounds）中标记任务（Quest）完成状态的 tag。这是一个纯运行时标记——dbf 无记录，值由服务端在对局中写入。

客户端仅在 `Entity.HandleTagChange()` 的条件链中使用此 tag 做 enum_only 引用：当 tag 变化发生时且不在实时战斗阶段（`!GetRealTimeBaconCombatPhaseHero()`），触发排行榜管理器发送 `QUEST_COMPLETE` 事件通知，用于在玩家信息面板上显示任务完成的视觉提示。

## 代码引用

### Entity.cs — `HandleTagChange()`（行：360-371）
```csharp
if (tag <= GAME_TAG.BACON_QUEST_COMPLETED)
{
    if (tag != GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED)
    {
        if (tag != GAME_TAG.BACON_QUEST_COMPLETED)
        {
            return;
        }
        if (!this.GetRealTimeBaconCombatPhaseHero())
        {
            PlayerLeaderboardManager.Get().NotifyPlayerTileEvent(
                base.GetTag(GAME_TAG.PLAYER_ID),
                PlayerLeaderboardManager.PlayerTileEvent.QUEST_COMPLETE, true);
            return;
        }
        return;
    }
```
在 HandleTagChange 的嵌套条件中，BACON_QUEST_COMPLETED 落入 `BACON_PLAYER_NUM_HERO_BUDDIES_GAINED < tag <= BACON_QUEST_COMPLETED` 区间后被捕获（line 364 的否定条件筛出）。当 tag 变化时，若不在实时战斗阶段，触发排行榜 QUEST_COMPLETE 通知事件，更新任务完成状态的视觉展示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PLAYER_NUM_HERO_BUDDIES_GAINED | 2346 | 同一条件分支中相邻的 tag，共同落在此数值区间 |
| PLAYER_ID | 30 | HandleTagChange 中同时读取的 tag，用于定位触发事件的玩家 |

## 值语义

**类型**：布尔（运行时标记，存在即表示任务完成）

dbf 无记录，值由服务端在对局中动态设置。确切的值域和写入时机无法从客户端代码获得。
