# TEAM_ID (31)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证 — GetTag 存在

## 机制

TEAM_ID 标记玩家所属的队伍编号。在 Player 类中通过 `GetTag(GAME_TAG.TEAM_ID)` 读取，提供 `GetTeamId()` 查询方法。

在合作/双人模式中，同一队伍的玩家共享相同的 TEAM_ID 值。`IsTeamLeader()` 方法通过比较 `PLAYER_ID` 和 `TEAM_ID` 判断当前玩家是否为队长（PLAYER_ID == TEAM_ID 时为队长）。

### 值的来源

运行时由服务端在对局开始时写入。dbf 无记录——纯运行时 tag。

### 生命周期

客户端通过 GetTeamId() 方法读取。对局中值推测不会变化（队伍分配在开局后固定）。写入方未在客户端代码中。

## 代码引用

### Player.cs — `GetTeamId()` / `IsTeamLeader()`（行：321-330）

```csharp
public int GetTeamId()
{
    return base.GetTag(GAME_TAG.TEAM_ID);
}

public bool IsTeamLeader()
{
    return this.GetPlayerId() == this.GetTeamId();
}
```

GetTeamId() 直接读取 TEAM_ID tag 值。IsTeamLeader() 使用 GetPlayerId()（读取 PLAYER_ID=30）与 GetTeamId() 比较——当玩家 ID 等于队伍 ID 时判断为队长。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | IsTeamLeader() 中与 TEAM_ID 比较，判断当前玩家是否为队长 |
| BACON_DUO_TEAM_ID | 3095 | 酒馆战棋双人模式中的队伍 ID，命名模式相似 |
| BACON_DUO_TEAMMATE_PLAYER_ID | 2939 | 酒馆战棋双人模式队友玩家 ID，同属双人队伍系统 |

## 值语义

**类型**：数值（队伍编号）

| 值 | 含义 |
|----|------|
| 整数 | 队伍 ID，推测 1=队伍 1, 2=队伍 2。与 PLAYER_ID 相等时表示该玩家为队长 |

客户端代码中仅通过 GetTag 读取值，无写入证据。值的范围推测由服务端在对局初始化时分配。

## dbf 数据

dbf 无记录——纯运行时 tag，值由服务端动态分配。
