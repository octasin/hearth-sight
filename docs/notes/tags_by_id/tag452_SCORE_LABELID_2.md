# SCORE_LABELID_2 (452)

## 机制

第二栏（中央栏）分数标签 ID——ScoreScreen 记分板系统的中央栏标签。与 SCORE_VALUE_2 (453) 配对：LABELID 是标签文本的 dbf ScoreLabel 引用，VALUE 是该栏的数值。

### ScoreScreen 记分板系统

冒险模式（Solo Adventures）中使用 ScoreScreen 展示任务进度，包含三栏：

| 栏位 | Label tag | Value tag | UI 位置 |
|------|-----------|-----------|---------|
| 左栏 | SCORE_LABELID_1 (450) | SCORE_VALUE_1 (451) | m_ScoreBoxLeft |
| 中栏 | **SCORE_LABELID_2 (452)** | SCORE_VALUE_2 (453) | m_ScoreBoxCenter |
| 右栏 | SCORE_LABELID_3 (454) | SCORE_VALUE_3 (455) | m_ScoreBoxRight |

### 数据读取与渲染

`ScoreScreen.UpdateScoreBoxes()` 为每一栏调用 `UpdateScoreBox(scoreBoxPrefab, labelTag, valueTag)`，内部通过 `GetLabelAndScore()` 从 FriendlySidePlayer（优先）或 GameEntity 读取 tag 值。若 labelId=0 则该栏隐藏。

LABELID 值通过 `GameDbf.ScoreLabel.GetRecord(labelId)` 查询 dbf SCORE_LABEL 表获取本地化文本。

### 值的来源

运行时由游戏逻辑设定。CARD_TAG 中无记录（0 条）—— label ID 来自 dbf ScoreLabel 表，不存储在卡牌定义中。

### 生命周期

- 对局开始：游戏逻辑根据关卡设定 SCORE_LABELID_2
- 对局中：label 固定不变
- 客户端读取：ScoreScreen 初始化时读取并渲染

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
SCORE_LABELID_2 = 452,
```

### ScoreScreen.cs — 更新中央栏
```csharp
this.UpdateScoreBox(this.m_ScoreBoxCenter, GAME_TAG.SCORE_LABELID_2, GAME_TAG.SCORE_VALUE_2);
```

### ScoreScreen.cs — GetLabelAndScore 读取逻辑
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

### ScoreScreen.cs — 查询 ScoreLabel dbf 表获取文本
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
component.m_Value.Text = num2.ToString();
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SCORE_VALUE_2 | 453 | 中栏分数值——与 SCORE_LABELID_2 配对 |
| SCORE_LABELID_1 | 450 | 左栏标签——同一 ScoreScreen 中的相邻栏 |
| SCORE_LABELID_3 | 454 | 右栏标签——同一 ScoreScreen 中的相邻栏 |
| SCORE_FOOTERID | 751 | 记分板底部文本标签 |

## 值语义

**类型**：引用（dbf ScoreLabel 记录 ID）

| 值 | 含义 |
|----|------|
| 0 | 无标签——中央栏不显示 |
| N | ScoreLabel dbf 记录 ID——用于查找显示文本 |

CARD_TAG 中无记录。

## 未确认汇总

无。ScoreScreen.cs 完整描述了读取、配对和 UI 渲染流程。
