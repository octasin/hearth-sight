# RULEBOOK (1430)

## 机制

此 tag 标记一张卡牌为"规则书"（Rulebook）类型——用于展示游戏规则或说明文本的特殊卡牌。

两个消费场景：
1. **EntityBase.IsRulebook()**：提供统一的 `IsRulebook()` 判断方法（内部 `HasTag(GAME_TAG.RULEBOOK)`），被其他系统用于识别规则书卡牌。
2. **ActorNames 卡牌 prefab 选择**：在决定卡牌 Actor prefab 时，检查此 tag 作为卡牌类型分类的一部分（与 QUESTLINE、SIGIL、OBJECTIVE、PUZZLE 等并列）。注意：若卡牌同时是 BobQuest，则优先使用 BobQuest prefab 而非规则书 prefab。

### 值的来源

CARD_TAG 中无记录（0 条）。此 tag 可能在卡牌定义中预设（dbf），也可能是运行时设置。客户端仅消费。

### 生命周期

卡牌加载时确定。对局中不变。

## 代码引用

### EntityBase.cs — `IsRulebook()`（行：646-648）
```csharp
public bool IsRulebook()
{
    return this.HasTag(GAME_TAG.RULEBOOK);
}
```
提供统一的规则书判断接口。

### ActorNames.cs — 卡牌 prefab 选择（行：129-138）
```csharp
bool flag4 = entityBase.HasTag(GAME_TAG.QUESTLINE);
bool flag5 = entityBase.HasTag(GAME_TAG.SIGIL);
bool flag6 = entityBase.HasTag(GAME_TAG.OBJECTIVE);
bool flag7 = entityBase.HasTag(GAME_TAG.PUZZLE);
bool flag8 = entityBase.HasTag(GAME_TAG.RULEBOOK);
if (entityBase != null && entityBase.IsBobQuest())
{
    return "Card_Play_Bacon_Bob_Quest.prefab:...";
}
```
在卡牌 actor prefab 选择逻辑中，`flag8`（RULEBOOK）作为卡牌类型分类的一部分。BobQuest 优先于规则书。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUESTLINE | 1491 | 同一 prefab 选择代码块并列检查 |
| SIGIL | 1442 | 同上 |
| OBJECTIVE | 1551 | 同上 |
| PUZZLE | 1598 | 同上 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或未设置 | 不是规则书卡牌 |
| 1 | 是规则书卡牌 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 哪些具体卡牌携带此 tag | CARD_TAG 中无记录 | 可能由服务端设置或仅在特定模式使用 |
| 2 | 规则书卡牌的具体视觉表现 | ActorNames 中仅作为判断标志参与后续逻辑，prefab 路径未完整展示 | 需更多 ActorNames 上下文 |
