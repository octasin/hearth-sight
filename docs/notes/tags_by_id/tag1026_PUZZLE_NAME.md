# PUZZLE_NAME (1026)

## 机制

谜题模式中当前谜题的标识。挂载在 GameEntity 上，存储一个 card ID（EntityDef ID），用于在回合开始提示中显示谜题名称。

PuzzleTurnStartIndicator.Show() 从 GameEntity 读取此 tag 值作为 card ID，通过 DefLoader.GetEntityDef() 查询对应的 EntityDef，再用 GetName() 获取卡牌名称文本。这个文本被赋值给 m_PuzzleNameText（UberText 组件），显示在谜题的回合开始界面上。

tag 值是整数，语义为 card ID 引用（非枚举），因此需要 DefLoader 将数字映射到实际的 EntityDef 才能获得可读名称。

### 值的来源

服务端设置。客户端代码中未找到 SetTag 调用。

### 生命周期

在谜题对局初始化时由服务端赋值。客户端仅 Show() 时读取，未观察到运行时变更，但无法排除服务端在特殊情况下修改。

## 代码引用

### PuzzleTurnStartIndicator.cs — `Show()`（行：7-49）
```csharp
public override void Show()
{
    if (this.m_ProgressText == null)
    {
        Log.Gameplay.PrintError(
            "PuzzleTurnStartIndicator.Show(): m_ProgressText on {0} is null, ...", ...);
        return;
    }
    if (this.m_ProgressText == null)  // 注：应为 m_PuzzleNameText，实际代码有 copy-paste bug
    {
        Log.Gameplay.PrintError(
            "PuzzleTurnStartIndicator.Show(): m_PuzzleNameText on {0} is null, ...", ...);
        return;
    }
    ZoneSecret secretZone = GameState.Get().GetFriendlySidePlayer().GetSecretZone();
    GameEntity gameEntity = GameState.Get().GetGameEntity();
    Entity puzzleEntity = secretZone.GetPuzzleEntity();
    if (puzzleEntity != null)
    {
        this.m_ProgressText.Text = string.Format(
            GameStrings.Get("BOTA_PUZZLE_PROGRESS"),
            puzzleEntity.GetTag(GAME_TAG.PUZZLE_PROGRESS),
            puzzleEntity.GetTag(GAME_TAG.PUZZLE_PROGRESS_TOTAL));
        int tag = gameEntity.GetTag(GAME_TAG.PUZZLE_NAME);
        EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
        if (entityDef != null)
        {
            this.m_PuzzleNameText.Text = entityDef.GetName();
        }
        else
        {
            Log.Gameplay.PrintError(
                "PuzzleTurnStartIndicator.Show(): could not find name for card ID {0}, ...", ...);
            this.m_PuzzleNameText.Text = "";
        }
    }
    base.Show();
}
```
PUZZLE_NAME 的唯一消费代码。从 GameEntity 读取 card ID，查 EntityDef 取名称文本。如果 card ID 无效（DefLoader 返回 null），记录错误并显示空字符串。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PUZZLE_COMPLETED | 984 | 同体系：谜题完成状态 |
| PREVIOUS_PUZZLE_COMPLETED | 1042 | 同体系：前一谜题完成状态 |
| PUZZLE_MODE | 1073 | 同体系：谜题模式开关 |
| PUZZLE_PROGRESS | — | 同函数内读取：谜题进度（当前步数） |
| PUZZLE_PROGRESS_TOTAL | — | 同函数内读取：谜题总步数 |

## 值语义

**类型**：整数（card ID 引用）

| 值 | 含义 |
|----|------|
| card ID | DefLoader.GetEntityDef(ID) 可查到的卡牌 EntityDef，其名称即为谜题名称 |
| 无效 ID | DefLoader 返回 null，谜题名称显示为空字符串，同时输出错误日志 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | PuzzleTurnStartIndicator.Show() 第 17 行检查 `m_ProgressText == null` 两次（第一次 m_ProgressText，第二次注释说 m_PuzzleNameText 但代码写的也是 m_ProgressText）——这是否是反编译 copy-paste bug，还是实际编译代码中第二个检查的是 m_PuzzleNameText | 反编译可能丢失了字段名信息 | 日志字符串引用 "m_PuzzleNameText"，说明意图是检查 m_PuzzleNameText |
| 2 | 服务端在什么条件下设置此 tag、card ID 的取值范围 | 无服务端代码 | 相关 tag 含 PUZZLE_MODE(1073)，仅在谜题模式下有意义 |
| 3 | PUZZLE_PROGRESS 和 PUZZLE_PROGRESS_TOTAL 的 tag ID | 未在 GAME_TAG.cs 中找到对应枚举；可能是反编译时未包含的枚举，或这些名称是运行时引用 | PuzzleTurnStartIndicator.cs 使用 GAME_TAG.PUZZLE_PROGRESS 和 GAME_TAG.PUZZLE_PROGRESS_TOTAL，但 GAME_TAG.cs 搜索未找到这些枚举定义 |
