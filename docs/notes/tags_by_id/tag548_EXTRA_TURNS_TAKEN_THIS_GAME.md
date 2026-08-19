# EXTRA_TURNS_TAKEN_THIS_GAME (548)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 27 files, 27 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

EXTRA_TURNS_TAKEN_THIS_GAME 是一个运行时计数器，记录当前对局中已发生的额外回合（extra turn）总数。在 PvE 地下城/冒险模式中，客户端通过计算 `TURN - EXTRA_TURNS_TAKEN_THIS_GAME` 得到"有效回合数"，用于驱动剧情配音（VO）和任务事件在正确的回合触发。

核心逻辑（MissionEntity.HandleStartOfTurn）：如果当前回合是额外回合（IS_CURRENT_TURN_AN_EXTRA_TURN 非零），直接跳过 VO 处理；如果是普通回合，用 TURN 减去 EXTRA_TURNS_TAKEN_THIS_GAME 得到 effective turn，传给 VO handler。这确保额外回合（如由卡牌效果产生的额外回合）不会触发新的剧情对话——额外回合被映射回它们所属的原始回合。

27 个文件全部遵循相同模式：GetTag 读取此 tag，配合 TURN 做减法计算有效回合。

### 值的来源

服务端在每次额外回合发生时递增。dbf 无记录——纯粹的运行时计数器。所有 27 处调用均为 GetTag 读取，客户端无 SetTag 写入。

### 生命周期

每次额外回合时服务端递增。客户端 dungeon 脚本在回合开始时（HandleStartOfTurn 或 MissionEvent 处理）读取。对局中值单调递增——额外回合数只增不减。

## 代码引用

### MissionEntity.cs — `HandleStartOfTurn()` 核心逻辑（行：365-378）

```csharp
protected void HandleStartOfTurn(int turn)
{
    if (GameState.Get().GetGameEntity().GetTag(GAME_TAG.IS_CURRENT_TURN_AN_EXTRA_TURN) != 0)
    {
        return;
    }
    int turn2 = turn - GameState.Get().GetGameEntity().GetTag(GAME_TAG.EXTRA_TURNS_TAKEN_THIS_GAME);
    if (this.m_voHandler != null)
    {
        GameEntity.Coroutines.StartCoroutine(this.m_voHandler.HandleStartOfTurnWithTiming(turn2));
        return;
    }
    GameEntity.Coroutines.StartCoroutine(this.HandleStartOfTurnWithTiming(turn2));
}
```

**消费方式**：所有 dungeon 脚本的基类模板。额外回合直接跳过；普通回合计算 effective turn = TURN - EXTRA_TURNS_TAKEN_THIS_GAME。

### ULDA_Dungeon.cs — MissionEvent 中的有效回合（行：1976）

```csharp
int num2 = base.GetTag(GAME_TAG.TURN) - GameState.Get().GetGameEntity().GetTag(GAME_TAG.EXTRA_TURNS_TAKEN_THIS_GAME);
```

### VoPlaybackHandler.cs — VO 回放对齐（行：120）

```csharp
GameEntity gameEntity = GameState.Get().GetGameEntity();
gameEntity.GetTag(GAME_TAG.TURN);
gameEntity.GetTag(GAME_TAG.EXTRA_TURNS_TAKEN_THIS_GAME);
```

### 完整消费文件清单（27 个）

所有文件均使用 `GetTag(GAME_TAG.EXTRA_TURNS_TAKEN_THIS_GAME)` 计算有效回合：

| 分类 | 文件 | 数量 |
|------|------|------|
| 基类 | MissionEntity.cs | 1 |
| 冒险副本 | BTA_Dungeon.cs, BTA_Dungeon_Heroic.cs, DRGA_Evil_Fight_11.cs, RLK_Prologue_Dungeon.cs, TB_BattleoftheBands_Dungeon.cs, TB_MagicalGuardians_Dungeon.cs, Tutorial_Dungeon.cs, ULDA_Dungeon.cs | 8 |
| 英雄之书 (BoH) | BoH_Anduin/Faelin/Guldan/Illidan/Malfurion/Thrall/Valeera_Dungeon.cs | 7 |
| 佣兵之书 (BOM) | BOM_01-10 (Rokara/Xyrella/Guff/Kurtrus/Tamsin/Cariel/Scabbs/Tavish/Brukan/Dawngrasp)_Dungeon.cs | 10 |
| 其他 | VoPlaybackHandler.cs | 1 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TURN | 20 | 有效回合计算中作为被减数（`TURN - EXTRA_TURNS_TAKEN_THIS_GAME`），两者配合得到基准回合 |
| IS_CURRENT_TURN_AN_EXTRA_TURN | 547 | MissionEntity.HandleStartOfTurn 中作为前置检查——额外回合直接跳过 VO，不进入减法逻辑 |

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 尚无额外回合发生（对局初始状态） |
| N > 0 | 已发生 N 次额外回合 |

从 `TURN - EXTRA_TURNS_TAKEN_THIS_GAME` 的减法模式可见：值越大，有效回合与当前 TURN 的偏移越大。写入方未在客户端代码中——推测由服务端在每次额外回合结算后递增。

dbf 无记录——纯运行时 tag。
