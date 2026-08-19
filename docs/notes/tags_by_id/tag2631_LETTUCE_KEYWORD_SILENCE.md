# LETTUCE_KEYWORD_SILENCE (2631)

## 机制

LETTUCE_KEYWORD_SILENCE 是佣兵模式（Lettuce 为 Hearthstone Mercenaries 的开发代号）中的"沉默"关键字 tag。用于标记某张佣兵卡牌带有沉默关键字。

此 tag 在 dbf 中有 3 条记录，均为 `isReferenceTag`（引用 tag），值均为 1，指向同一张卡牌——**Korrak the Bloodrager**（佣兵角色）。这意味着此卡牌在 UI 上会显示"沉默"关键字图标。

此 tag 是静态标记 tag（Reference Tag），仅声明"此卡牌有关键字"，不执行沉默的实际游戏逻辑。实际的沉默效果由服务端 power 脚本处理。客户端代码中未找到 HasTag/GetTag/SetTag 消费端代码，tag 的用途仅限于 UI 关键字显示。

与标准模式的相关 tag 对比：
- `SILENCE` (339)：标准模式沉默关键字
- `SILENCED` (188)：随从被沉默后的状态标记
- `CANT_BE_SILENCED` (314)：免疫沉默

但客户端代码中未找到 LETTUCE_KEYWORD_SILENCE 与这些标准模式 tag 之间的直接代码关联。

### 值的来源

dbf 静态数据。卡牌 Korrak the Bloodrager 在 `CARD_TAG` 表中预设 `LETTUCE_KEYWORD_SILENCE = 1`，作为关键字标记（`isReferenceTag=1`）。

### 生命周期

对局前由 dbf 载入，对局中不变。此 tag 是静态关键字标记，不是运行时状态 tag。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。此 tag 仅在枚举中出现：

### GAME_TAG.cs — 枚举定义（行：877）

```csharp
// Token: 0x04010B2C RID: 68396
LETTUCE_KEYWORD_SILENCE = 2631,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_CHARGE | 2779 | 同为佣兵模式关键字 tag（`LETTUCE_` 前缀） |
| SILENCE | 339 | 标准模式沉默关键字，功能上为佣兵版的对应 tag |
| SILENCED | 188 | 标准模式被沉默的状态标记 |
| CANT_BE_SILENCED | 314 | 标准模式免疫沉默标记 |

## 值语义

**类型**：布尔（引用 tag——标记"有/无此关键字"）
**CARD_TAG 记录数**：3 条（脚本 `_query_card_tag.py` 查询确认，cardId 84777/84778/84779，均对应 Korrak the Bloodrager，值=1，isReferenceTag=1）

| 值 | 含义 |
|----|------|
| 0 或缺失 | 无沉默关键字 |
| 1 | 此卡牌有沉默关键字 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 沉默在佣兵模式中的具体效果和行为——与标准模式 SILENCE(339) 的机制差异 | 服务端 power 脚本中实现，客户端代码不可得 | 标准模式沉默：移除随从的所有效果和伤害。佣兵模式可能有不同规则（回合制、速度值、技能冷却等维度） |
| 2 | 3 条 CARD_TAG 记录为何对应同一张卡牌（Korrak the Bloodrager）出现 3 次 | 未确认——可能是 dbf 中同一卡牌的不同版本或品质变体 | cardId 84777/84778/84779，CARD.json 中均映射到 "Korrak the Bloodrager" |
