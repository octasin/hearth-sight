# SCORE_LABELID_3 (454)

## 机制

第三栏（右栏）分数标签 ID——ScoreScreen 记分板系统的右栏标签。与 SCORE_VALUE_3 (455) 配对：LABELID 是标签文本的 dbf ScoreLabel 引用，VALUE 是该栏的数值。

### ScoreScreen 记分板系统

三栏结构：

| 栏位 | Label tag | Value tag | UI 位置 |
|------|-----------|-----------|---------|
| 左栏 | SCORE_LABELID_1 (450) | SCORE_VALUE_1 (451) | m_ScoreBoxLeft |
| 中栏 | SCORE_LABELID_2 (452) | SCORE_VALUE_2 (453) | m_ScoreBoxCenter |
| 右栏 | **SCORE_LABELID_3 (454)** | SCORE_VALUE_3 (455) | m_ScoreBoxRight |

### 数据读取与渲染

流程与 SCORE_LABELID_1 / SCORE_LABELID_2 完全一致：
1. `ScoreScreen.UpdateScoreBoxes()` 调用 `UpdateScoreBox(m_ScoreBoxRight, SCORE_LABELID_3, SCORE_VALUE_3)`
2. `GetLabelAndScore()` 从 FriendlySidePlayer（优先）或 GameEntity 读取
3. 若 labelId=0 则隐藏右栏
4. 通过 `GameDbf.ScoreLabel.GetRecord(labelId)` 获取本地化标签文本

### 值的来源

运行时由游戏逻辑设定。CARD_TAG 中无记录（0 条）。

### 生命周期

- 对局开始：游戏逻辑根据关卡设定 SCORE_LABELID_3
- 对局中：不变
- 客户端读取：ScoreScreen 初始化时渲染

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
SCORE_LABELID_3 = 454,
```

### ScoreScreen.cs — 更新右栏
```csharp
this.UpdateScoreBox(this.m_ScoreBoxRight, GAME_TAG.SCORE_LABELID_3, GAME_TAG.SCORE_VALUE_3);
```

### GameState.cs — HasScoreLabels 检查所有三栏
```csharp
private bool HasScoreLabels(global::Entity entity)
{
    return entity.HasTag(GAME_TAG.SCORE_LABELID_1) 
        || entity.HasTag(GAME_TAG.SCORE_LABELID_2) 
        || entity.HasTag(GAME_TAG.SCORE_LABELID_3) 
        || entity.HasTag(GAME_TAG.SCORE_FOOTERID);
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SCORE_VALUE_3 | 455 | 右栏分数值——与 SCORE_LABELID_3 配对 |
| SCORE_LABELID_1 | 450 | 左栏标签——同一 ScoreScreen 系统 |
| SCORE_LABELID_2 | 452 | 中栏标签——同一 ScoreScreen 系统 |
| SCORE_FOOTERID | 751 | 记分板底部文本——HasScoreLabels 中一并检查 |

## 值语义

**类型**：引用（dbf ScoreLabel 记录 ID）

| 值 | 含义 |
|----|------|
| 0 | 无标签——右栏不显示 |
| N | ScoreLabel dbf 记录 ID |

CARD_TAG 中无记录。

## 未确认汇总

无。ScoreScreen.cs 完整描述了三栏标签/分数的统一读取和渲染流程。
