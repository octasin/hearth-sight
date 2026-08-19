# SCORE_LABELID_1 (450)

## 机制

第一栏分数标签 ID——ScoreScreen 记分板系统的一部分，存储对应当前对局的 score label 记录 ID。与 SCORE_VALUE_1 (451) 配对工作：LABELID 是标签文本的 dbf 引用，VALUE 是该栏的数值。

### ScoreScreen 记分板系统

冒险模式（Solo Adventures）中部分关卡使用 ScoreScreen 展示任务进度。系统包含三栏（左/中/右）：

| 栏位 | Label tag | Value tag |
|------|-----------|-----------|
| 左栏 | SCORE_LABELID_1 (450) | SCORE_VALUE_1 (451) |
| 中栏 | SCORE_LABELID_2 (452) | SCORE_VALUE_2 (453) |
| 右栏 | SCORE_LABELID_3 (454) | SCORE_VALUE_3 (455) |

外加 SCORE_FOOTERID (751) 作为底部文本。

### GetLabelAndScore 读取逻辑

`ScoreScreen.GetLabelAndScore()` 首先从 FriendlySidePlayer 读取 labelTag/valueTag，若 labelId=0 则回退到 GameEntity 读取。这意味着分数可以挂在玩家或全局游戏实体上。

LABELID 的值通过 `GameDbf.ScoreLabel.GetRecord(labelId)` 查找 dbf 中的 SCORE_LABEL 表获取显示文本。

### 值的来源

运行时由游戏逻辑设定。CARD_TAG 中无记录（0 条）—— label ID 是 dbf ScoreLabel 表的引用，不存储在卡牌定义中。

### 生命周期

- 对局开始：游戏逻辑根据关卡设定 SCORE_LABELID_1
- 对局中：不变（label 文本固定，value 随时更新）
- ScoreScreen 显示时：从玩家/GameEntity 读取并渲染

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
SCORE_LABELID_1 = 450,
```

### ScoreScreen.cs — 初始化记分板
```csharp
private void UpdateScoreBoxes()
{
    this.UpdateScoreBox(this.m_ScoreBoxLeft, GAME_TAG.SCORE_LABELID_1, GAME_TAG.SCORE_VALUE_1);
    this.UpdateScoreBox(this.m_ScoreBoxCenter, GAME_TAG.SCORE_LABELID_2, GAME_TAG.SCORE_VALUE_2);
    this.UpdateScoreBox(this.m_ScoreBoxRight, GAME_TAG.SCORE_LABELID_3, GAME_TAG.SCORE_VALUE_3);
}
```

### ScoreScreen.cs — 读取标签和分数
```csharp
private void GetLabelAndScore(GAME_TAG labelTag, GAME_TAG valueTag, out int labelId, out int value)
{
    Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
    labelId = friendlySidePlayer.GetTag(labelTag);
    if (labelId != 0)
    {
        value = friendlySidePlayer.GetTag(valueTag);
        return;
    }
    GameEntity gameEntity = GameState.Get().GetGameEntity();
    labelId = gameEntity.GetTag(labelTag);
    // ...
}
```

### ScoreScreen.cs — 查询 ScoreLabel dbf 表
```csharp
ScoreLabelDbfRecord record = GameDbf.ScoreLabel.GetRecord(num);
if (record == null)
{
    Error.AddDevWarning("Error", "ScoreScreen.UpdateScoreBox() - There is no ScoreLabel record for id {0}.", ...);
}
else
{
    component.m_Label.Text = record.Text.GetString();
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SCORE_VALUE_1 | 451 | 左栏分数值——与 SCORE_LABELID_1 配对，label 是文本引用，value 是数值 |
| SCORE_LABELID_2 | 452 | 中栏分数标签 |
| SCORE_LABELID_3 | 454 | 右栏分数标签 |
| SCORE_FOOTERID | 751 | 记分板底部文本 |

## 值语义

**类型**：引用（dbf ScoreLabel 记录 ID）

| 值 | 含义 |
|----|------|
| 0 | 无标签——该栏不显示 |
| N | ScoreLabel dbf 记录 ID——用于查找显示文本 |

CARD_TAG 中无记录。

## 未确认汇总

无。ScoreScreen.cs 完整描述了标签/分数的读取、配对和 UI 渲染流程。
