# SCORE_VALUE_1 (451)

## 机制

第一栏分数值——ScoreScreen 记分板系统的左栏数值，存储任务进度/分数的当前计数值。与 SCORE_LABELID_1 (450) 配对：VALUE 是显示的数字，LABELID 是描述此数字含义的文本标签。

### ScoreScreen 记分板系统

冒险模式中使用三栏记分板展示任务进度：

| 栏位 | Label tag | Value tag |
|------|-----------|-----------|
| 左栏 (Left) | SCORE_LABELID_1 (450) | **SCORE_VALUE_1 (451)** |
| 中栏 (Center) | SCORE_LABELID_2 (452) | SCORE_VALUE_2 (453) |
| 右栏 (Right) | SCORE_LABELID_3 (454) | SCORE_VALUE_3 (455) |

### 卡牌文本中的引用

`ScoreValueCountDownCardTextBuilder` 使用 SCORE_VALUE_1 和 SCORE_VALUE_2 构建进度卡牌文本：
- `BuildCardTextInHand()` 将卡牌模板文本中的 `@` 替换为 SCORE_VALUE_1 的值
- `GetProgressRemaining()` 计算 `SCORE_VALUE_1 - SCORE_VALUE_2` 作为剩余进度
- `OnTagChange()` 监听 SCORE_VALUE_1 / SCORE_VALUE_2 变更并实时刷新 UI

### 战斗中的使用

- **TheDarknessProgressSpell**：黑暗之种进度法术，读取 SCORE_VALUE_1 作为进度目标值，展示 "X/Y" 格式的进度文本
- **TriggerSpellController**：触发器法术控制器，在结算触发关键字 2129 时检查 `SCORE_VALUE_2 + 1 < SCORE_VALUE_1` 判断是否仍可触发

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 328 条记录，distinct values: [0,1,2,3,4,5,6,7,12,14,15,16,30,10000]。值范围广是因为不同关卡的初始分数/目标值不同。

### 生命周期

- 对局开始：从 dbf 初始化（卡牌定义的初始分数值）
- 对局中：通过游戏逻辑更新（进度增加时修改 SCORE_VALUE_1）
- 客户端：ScoreScreen 读取并渲染，ScoreValueCountDownCardTextBuilder 用于卡牌文本，TheDarknessProgressSpell 展示进度，TriggerSpellController 判断触发条件

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
SCORE_VALUE_1 = 451,
```

### ScoreScreen.cs — 更新记分板左栏（行 87）
```csharp
this.UpdateScoreBox(this.m_ScoreBoxLeft, GAME_TAG.SCORE_LABELID_1, GAME_TAG.SCORE_VALUE_1);
```
ScoreScreen 调用 UpdateScoreBox 将 LABELID_1 和 VALUE_1 配对渲染。

### ScoreValueCountDownCardTextBuilder.cs — 卡牌文本和进度计算（行 31-62）
```csharp
// 计算剩余进度
private int GetProgressRemaining(Entity entity)
{
    int tag = entity.GetTag(GAME_TAG.SCORE_VALUE_1);
    int tag2 = entity.GetTag(GAME_TAG.SCORE_VALUE_2);
    int num = tag - tag2;
    if (num < 0) num = 0;
    return num;
}

// 手牌文本中替换占位符
public override string BuildCardTextInHand(EntityDef entityDef)
{
    string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
    string newValue = entityDef.GetTag(GAME_TAG.SCORE_VALUE_1).ToString();
    return TextUtils.TransformCardText(rawCardTextInHand.Replace("@", newValue), null);
}
```
BuildCardTextInHand 将模板中的 `@` 替换为 SCORE_VALUE_1；GetProgressRemaining 计算 VALUE_1 - VALUE_2。

### ScoreValueCountDownCardTextBuilder.cs — Tag 变更实时刷新（行 45-62）
```csharp
public override void OnTagChange(Card card, TagDelta tagChange)
{
    GAME_TAG tag = (GAME_TAG)tagChange.tag;
    if (tag == GAME_TAG.SCORE_VALUE_1 || tag == GAME_TAG.SCORE_VALUE_2)
    {
        actor.UpdateTextComponents();
        return;
    }
    base.OnTagChange(card, tagChange);
}
```
SCORE_VALUE_1 或 SCORE_VALUE_2 变化时立即刷新卡牌文本组件。

### TheDarknessProgressSpell.cs — 黑暗之种进度展示（行 27）
```csharp
int? num2 = ((entity != null) ? new int?(entity.GetTag(GAME_TAG.SCORE_VALUE_1)) : null);
int valueOrDefault = num2.GetValueOrDefault();
this.m_ProgressText.Text = GameStrings.Format("GAMEPLAY_PROGRESS_X_OF_Y", new object[]
{
    num,
    valueOrDefault
});
```
读取 SCORE_VALUE_1 作为进度目标值 Y，展示 "X/Y" 格式。

### TriggerSpellController.cs — 触发器条件判断（行 291）
```csharp
int tag = entity.GetTag(GAME_TAG.SCORE_VALUE_1);
if (entity.GetTag(GAME_TAG.SCORE_VALUE_2) + 1 < tag)
{
    return false;
}
```
触发关键字 2129 的结算中，检查 VALUE_2 + 1 < VALUE_1 判断是否已达目标。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SCORE_LABELID_1 | 450 | 左栏标签 ID——与 SCORE_VALUE_1 配对 |
| SCORE_VALUE_2 | 453 | 中栏分数值——GetProgressRemaining 中用 SCORE_VALUE_1 - SCORE_VALUE_2 计算剩余 |
| SCORE_VALUE_3 | 455 | 右栏分数值——同一 ScoreScreen 中的第三栏 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无分数/未设置 |
| 1-30 | 常规任务进度值 |
| 10000 | 特殊目标值（可能是"无限/非常大的数"占位符） |

dbf 中 328 条记录，distinct values: 0,1,2,3,4,5,6,7,12,14,15,16,30,10000。

## 未确认汇总

无。ScoreScreen.cs、ScoreValueCountDownCardTextBuilder.cs、TheDarknessProgressSpell.cs、TriggerSpellController.cs 完整覆盖了消费端行为。
