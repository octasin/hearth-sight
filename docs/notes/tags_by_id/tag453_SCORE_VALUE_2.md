# SCORE_VALUE_2 (453)

## 机制

第二栏（中央栏）分数值——ScoreScreen 记分板系统的中央栏数值。与 SCORE_LABELID_2 (452) 配对：VALUE 是显示的数字，LABELID 是描述文本标签。

### ScoreScreen 记分板系统

三栏结构：

| 栏位 | Label tag | Value tag |
|------|-----------|-----------|
| 左栏 | SCORE_LABELID_1 (450) | SCORE_VALUE_1 (451) |
| 中栏 | SCORE_LABELID_2 (452) | **SCORE_VALUE_2 (453)** |
| 右栏 | SCORE_LABELID_3 (454) | SCORE_VALUE_3 (455) |

### 卡牌文本中的使用

`ScoreValueCountDownCardTextBuilder` 使用 SCORE_VALUE_2：
- `GetProgressRemaining()` 计算 `SCORE_VALUE_1 - SCORE_VALUE_2` 得到剩余进度值
- `OnTagChange()` 监听 SCORE_VALUE_2 变更实时刷新卡牌 UI

`TheDarknessProgressSpell` 在 TaskList 中读取 SCORE_VALUE_2 获取进度数值用于法术特效。

`TriggerSpellController` 读取 SCORE_VALUE_1 检查触发条件。

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 59 条记录，distinct values: [0,1,2,3]。大部分值为 0（初始状态），少数为 1-3（初始进度/目标值）。

### 生命周期

- 对局开始：从 dbf 初始化
- 对局中：游戏逻辑更新进度值时修改
- 客户端：ScoreScreen 渲染、ScoreValueCountDownCardTextBuilder 用于卡牌文本

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
SCORE_VALUE_2 = 453,
```

### ScoreScreen.cs — 更新中央栏分数
```csharp
this.UpdateScoreBox(this.m_ScoreBoxCenter, GAME_TAG.SCORE_LABELID_2, GAME_TAG.SCORE_VALUE_2);
```

### ScoreValueCountDownCardTextBuilder.cs — 计算剩余进度
```csharp
private int GetProgressRemaining(Entity entity)
{
    int tag = entity.GetTag(GAME_TAG.SCORE_VALUE_1);
    int tag2 = entity.GetTag(GAME_TAG.SCORE_VALUE_2);
    int num = tag - tag2;
    if (num < 0) num = 0;
    return num;
}
```

### ScoreValueCountDownCardTextBuilder.cs — Tag 变更实时刷新
```csharp
if (tag == GAME_TAG.SCORE_VALUE_1 || tag == GAME_TAG.SCORE_VALUE_2)
{
    actor.UpdateTextComponents();
    return;
}
```

### TheDarknessProgressSpell.cs — 法术读取进度值
```csharp
if (this.m_taskList == null || !this.m_taskList.GetTagUpdatedValue(
    (sourceCard != null) ? sourceCard.GetEntity() : null, 
    GAME_TAG.SCORE_VALUE_2, ref num))
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SCORE_LABELID_2 | 452 | 中栏标签——与 SCORE_VALUE_2 配对 |
| SCORE_VALUE_1 | 451 | 左栏值——GetProgressRemaining 中用 SCORE_VALUE_1 - SCORE_VALUE_2 |
| SCORE_VALUE_3 | 455 | 右栏值——同一 ScoreScreen 中的第三栏 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 初始值/未设置 |
| 1-3 | 初始进度或目标值 |

dbf 中 59 条记录，distinct values: [0,1,2,3]。

## 未确认汇总

无。ScoreScreen.cs、ScoreValueCountDownCardTextBuilder.cs、TheDarknessProgressSpell.cs 完整覆盖了消费端。
