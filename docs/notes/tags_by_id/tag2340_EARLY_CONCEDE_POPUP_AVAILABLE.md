# EARLY_CONCEDE_POPUP_AVAILABLE (2340)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

EARLY_CONCEDE_POPUP_AVAILABLE 是 Player 实体上的布尔 tag，标记该玩家是否满足"提前投降弹窗"的触发条件。当此 tag 为 true 时，玩家在满足剩余条件（高血量、早期回合）下可以提前认输并获得进度结算，而非等到比赛正式结束。

`Player.IsEarlyConcedePopupAvailable()` 直接读取此 tag。该方法被 `GameMenu` 的投降流程调用：在判断是否允许提前投降时，GameMenu 依次检查当前回合数、血量、以及此 tag 是否为 true。在双人 Battlegrounds 模式下，还会叠加检查 `DUOS_QUEUED_NOT_ON_TEAM` 和 `BACON_DUOS_PUNISH_LEAVERS` 等惩罚条件。

写入方未在客户端代码中——此 tag 由服务端在特定对局条件下设置（如非排名模式、或对局达到可提前投降的阶段）。

## 代码引用

### Player.cs — `IsEarlyConcedePopupAvailable()`（行：861-864）
```csharp
public bool IsEarlyConcedePopupAvailable()
{
    return base.HasTag(GAME_TAG.EARLY_CONCEDE_POPUP_AVAILABLE);
}
```
Player 上的布尔查询方法。调用方为 `GameMenu` 的投降确认弹窗逻辑（`GameMenu.cs` 行 422），结合回合数和血量阈值判断是否展示提前投降选项。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ABANDONED_BY_TEAMMATE | 3480 | 双人模式中与 EARLY_CONCEDE 互斥——被队友抛弃时不触发提前投降 |
| DUOS_QUEUED_NOT_ON_TEAM | 3478 | 双人模式中配合检查——排队但不在队伍时加处罚警告 |
| BACON_DUOS_PUNISH_LEAVERS | 3494 | 双人模式中离队惩罚开关——影响投降提示内容 |
| CONCEDE_BUTTON_ALTERNATIVE_TEXT | 985 | 投降按钮备选文本——与投降 UI 相关 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不满足提前投降条件 |
| 1 | 允许弹出提前投降选项（需额外检查回合数和血量） |

dbf 无记录——纯运行时 tag，由服务端在对局中设置。
