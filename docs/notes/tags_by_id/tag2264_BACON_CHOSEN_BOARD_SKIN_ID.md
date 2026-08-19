# BACON_CHOSEN_BOARD_SKIN_ID (2264)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [enum_only], 1 files, 2 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

BACON_CHOSEN_BOARD_SKIN_ID 是一个数值 tag，记录酒馆战棋（Battlegrounds，内部代号 BACON）中当前选择的棋盘皮肤 ID。当此 tag 值变化时，客户端通过 `BaconBoard.Get()` 更新显示的棋盘皮肤。

从代码行为推测，这是一个纯视觉/装扮标记 tag：它不参与游戏逻辑计算，仅用于驱动棋盘皮肤 UI 的切换。tag 值是一个 ID 引用，指向特定的棋盘皮肤资源。

## 代码引用

### GameEntity.cs -- OnTagChanged handler（行：721-732）
```csharp
else if (tag <= GAME_TAG.BACON_CHOSEN_BOARD_SKIN_ID)
{
    if (tag == GAME_TAG.BOARD_VISUAL_STATE)
    {
        Board.Get().ChangeBoardVisualState((TAG_BOARD_VISUAL_STATE)change.newValue);
        return;
    }
    if (tag != GAME_TAG.BACON_CHOSEN_BOARD_SKIN_ID)
    {
        return;
    }
    BaconBoard baconBoard = BaconBoard.Get();
```
GameEntity 的 tag 变更处理中，通过枚举值区间检测（`tag <= BACON_CHOSEN_BOARD_SKIN_ID`）进入棋盘相关分支。当 tag 匹配 BACON_CHOSEN_BOARD_SKIN_ID 时，触发 BaconBoard 实例化/更新。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BOARD_VISUAL_STATE | -- | 同类——棋盘视觉状态 tag，在同一 OnTagChanged 分支中，同为棋盘视觉效果标记 |

## 值语义

**类型**：数值（推测为资产 ID 引用）

| 值 | 含义 |
|----|------|
| 具体数字 | 指向特定酒馆战棋棋盘皮肤资产的 ID |

推测基于：tag 名称含 "SKIN_ID" 和代码中触发 BaconBoard 更新的行为。具体值域未在客户端代码中验证。
