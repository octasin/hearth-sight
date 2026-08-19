# DOUBLE_FATIGUE_DAMAGE (1346)

## 机制

此 tag 控制疲劳伤害的倍率。挂载在 Player 实体上，当玩家进入疲劳时，客户端 FatigueSpellController 读取此 tag 的值来计算实际伤害。

计算公式为：`疲劳伤害 = 基础疲劳计数 * 2^(tag值)`。即 tag 值作为 2 的指数，决定伤害翻倍倍率。例如 tag 值为 1 时伤害翻倍（2x），值为 2 时四倍（4x），依此类推。

此 tag 使用 HasTag 判定是否启用翻倍机制，再用 GetTag 获取倍率指数。因此 tag 不存在或值为 0 时，2^0 = 1，伤害不变。

### 值的来源

CARD_TAG 中无记录（0 条），说明此 tag 不在 dbf 静态表中预设。值可能由服务端在运行时设置（如特定规则、aura 或英雄技能效果），客户端只读不写。

### 生命周期

疲劳伤害计算时读取（`OnFatigueActorLoadAttempted` 每次触发疲劳时调用）。因此对局中此 tag 被修改后，下次疲劳计算即生效。客户端不写入此 tag。

## 代码引用

### FatigueSpellController.cs — `OnFatigueActorLoadAttempted()`（行：55-86）
```csharp
Player controller = base.GetSource().GetController();
Player.Side controllerSide = controller.GetControllerSide();
bool flag = controllerSide == Player.Side.FRIENDLY;
this.m_fatigueActor = component;
UberText nameText = this.m_fatigueActor.GetNameText();
if (nameText != null)
{
    nameText.Text = GameStrings.Get("GAMEPLAY_FATIGUE_TITLE");
}
int num = this.m_fatigueTagChange.Value;
if (controller.HasTag(GAME_TAG.DOUBLE_FATIGUE_DAMAGE))
{
    num *= (int)Mathf.Pow(2f, (float)controller.GetTag(GAME_TAG.DOUBLE_FATIGUE_DAMAGE));
}
UberText powersTextObject = this.m_fatigueActor.GetPowersTextObject();
if (powersTextObject != null)
{
    powersTextObject.Text = GameStrings.Format("GAMEPLAY_FATIGUE_TEXT", new object[] { num });
}
```
在疲劳 Spell 控制器中，`m_fatigueTagChange.Value` 为基础疲劳计数，若玩家的 Player 实体有 DOUBLE_FATIGUE_DAMAGE tag，则将伤害乘以 `2^tag值`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| (无直接关联 tag) | — | 在客户端代码中未找到与此 tag 协同使用的其他 tag |

## 值语义

**类型**：数值（作为 2 的指数）

| 值 | 含义 |
|----|------|
| 0 或未设置 | 疲劳伤害不变（2^0 = 1） |
| 1 | 疲劳伤害翻倍（2^1 = 2） |
| 2 | 疲劳伤害四倍（2^2 = 4） |
| n | 疲劳伤害乘以 2^n |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 值由谁设置（来源） | CARD_TAG 无记录，客户端代码仅读取不写入 | 可能由服务端规则、英雄技能或 aura 在运行时设置 |
| 2 | 是否有上限 | 客户端代码使用 `Mathf.Pow(2f, tagValue)` 无限制 | 理论上 tag 值为 30 时可达到 2^30 倍，实际服务端可能有限制 |
