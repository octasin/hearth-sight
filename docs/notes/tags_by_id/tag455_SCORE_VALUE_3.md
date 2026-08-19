# SCORE_VALUE_3 (455)

## 机制

第三栏（右栏）分数值——ScoreScreen 记分板系统的右栏数值。与 SCORE_LABELID_3 (454) 配对：VALUE 是显示的数字，LABELID 是描述文本标签。

### ScoreScreen 记分板系统

三栏完整结构：

| 栏位 | Label tag | Value tag |
|------|-----------|-----------|
| 左栏 | SCORE_LABELID_1 (450) | SCORE_VALUE_1 (451) |
| 中栏 | SCORE_LABELID_2 (452) | SCORE_VALUE_2 (453) |
| 右栏 | SCORE_LABELID_3 (454) | **SCORE_VALUE_3 (455)** |

### 特殊使用：FB_BuildABrawl

`FB_BuildABrawl`（Build-A-Brawl 乱斗冒险）使用 SCORE_VALUE_3 追踪当前乱斗编号：
```csharp
this.brawl = this.friendlySidePlayer.GetTag(GAME_TAG.SCORE_VALUE_3);
Debug.Log("Brawl # " + this.brawl.ToString());
```
这说明 SCORE_VALUE_* 系列不仅用于记分板展示，冒险脚本也可复用为通用数据存储槽。

### 值的来源

运行时由游戏逻辑设定。CARD_TAG 中无记录（0 条）。

### 生命周期

- 对局开始：游戏逻辑设定初始值
- 对局中：游戏逻辑更新
- 客户端：ScoreScreen 渲染、冒险脚本读取

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
SCORE_VALUE_3 = 455,
```

### ScoreScreen.cs — 更新右栏分数
```csharp
this.UpdateScoreBox(this.m_ScoreBoxRight, GAME_TAG.SCORE_LABELID_3, GAME_TAG.SCORE_VALUE_3);
```

### FB_BuildABrawl.cs — 复用为乱斗编号
```csharp
this.brawl = this.friendlySidePlayer.GetTag(GAME_TAG.SCORE_VALUE_3);
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SCORE_LABELID_3 | 454 | 右栏标签——与 SCORE_VALUE_3 配对 |
| SCORE_VALUE_1 | 451 | 左栏值——同一系统 |
| SCORE_VALUE_2 | 453 | 中栏值——同一系统 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 未设置 |
| N | 记分板右栏数值 / 通用数据槽 |

CARD_TAG 中无记录。

## 未确认汇总

无。ScoreScreen.cs 和 FB_BuildABrawl.cs 覆盖了消费端使用场景。
