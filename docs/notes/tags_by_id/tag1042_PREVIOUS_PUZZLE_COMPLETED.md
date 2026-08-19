# PREVIOUS_PUZZLE_COMPLETED (1042)

## 机制

谜题/冒险模式中"前一关谜题是否已完成"的标记。挂载在 GameEntity 上，布尔型语义：0 表示前一关未完成，非零（通常为 1）表示已完成。

消费逻辑：各冒险的 MissionEntity 在对局初始化时读取此 tag 决定是否触发谜题解锁剧情。如果值为 0，会触发 MissionPause + HandleMissionEventWithTiming(520) 来播放入场/解锁动画；值 >= 1 时跳过该剧情，直接进入对局。

至少 12 个 MissionEntity 文件中使用了相同的 GetTag 模式（索引统计值，列表展示了 10 个 + 2 个未列出的额外文件），涵盖 Book of Heroes（BoH）、Book of Mercenaries（BOM）、谜题实验室（BOTA）、Rokara Prologue（RLK）和 Tavern Brawl 等冒险模式。

### 值的来源

服务端设置（依据前一关的实际完成状态）。客户端代码中未找到 SetTag 调用。

### 生命周期

对局初始化时读取一次，对局中不变。服务端跨对局持久化此状态——完成一关后下一关开始时此 tag 为非零。

## 代码引用

### BoH_Faelin_MissionEntity.cs — puzzle unlock 检查（行：356-361）
```csharp
if (GameState.Get().GetGameEntity().GetTag(GAME_TAG.PREVIOUS_PUZZLE_COMPLETED) == 0)
{
    this.MissionPause(true);
    yield return this.HandleMissionEventWithTiming(520);
    this.MissionPause(false);
}
```
前一关未完成（=0）时：暂停对局 → 播放剧情事件 520 → 恢复对局。多个 MissionEntity 使用相同模式（仅事件 ID 不同）。

### BOM_09_Brukan_MissionEntity.cs — 分叉处理（行：352-364）
```csharp
GameEntity gameEntity = GameState.Get().GetGameEntity();
if (gameEntity.GetTag(GAME_TAG.PREVIOUS_PUZZLE_COMPLETED) == 0)
{
    this.MissionPause(true);
    yield return this.HandleMissionEventWithTiming(520);
    this.MissionPause(false);
}
if (gameEntity.GetTag(GAME_TAG.PREVIOUS_PUZZLE_COMPLETED) == 1)
{
    this.MissionPause(true);
    yield return this.HandleMissionEventWithTiming(521);
    this.MissionPause(false);
}
```
唯一展示双值分支的文件：值 0 触发事件 520，值 1 触发事件 521，说明不同的完成状态可触发不同剧情。

### 涉及文件列表

所有使用相同 GetTag 模式的 MissionEntity 文件：
- BoH_Faelin_MissionEntity.cs
- BoH_Guldan_MissionEntity.cs
- BoH_Illidan_MissionEntity.cs
- BOM_07_Scabbs_MissionEntity.cs
- BOM_08_Tavish_MissionEntity.cs
- BOM_09_Brukan_MissionEntity.cs
- BOM_10_Dawngrasp_MissionEntity.cs
- BOTA_MissionEntity.cs
- RLK_Prologue_MissionEntity.cs
- TB_BattleoftheBands_MissionEntity.cs
- (+2 more)

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PUZZLE_COMPLETED | 984 | 同体系：当前谜题的完成状态 |
| PUZZLE_NAME | 1026 | 同体系：当前谜题的 card ID 标识 |
| PUZZLE_MODE | 1073 | 同体系：谜题模式开关 |

## 值语义

**类型**：布尔（语义上）/ 整数（实际存储）

| 值 | 含义 |
|----|------|
| 0 | 前一关谜题未完成——触发入场/解锁剧情 |
| 1 | 前一关谜题已完成——跳过入场剧情（或触发不同事件 521） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 是否为纯粹的跨对局持久标记——即服务端是否还在其他地方（如成就系统）使用此 tag | 客户端代码只在 MissionEntity 初始化时读取，服务端行为不可得 | tag 名为 "PREVIOUS"，暗示跨对局语义 |
| 2 | 值可能为 0 或 1（BOM_09 证明了两个值均被使用），是否存在值 2+（表示额外解锁阶段） | BOM_09_Brukan 有 0 和 1 两个分支（分别触发事件 520 和 521）；其他 MissionEntity 仅检查 ==0，说明大多数场景只需二值判断 | PREVIOUS_PUZZLE_COMPLETED 为 1 的含义对所有使用它的 Mission 一致（=已完成），只是 BOM_09 额外区分了事件类型 |
