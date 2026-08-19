# USE_ALTERNATE_CARD_TEXT (955)

## 机制

选择卡牌的备用文本版本。许多卡牌在 dbf 中预定义了多套描述文本（通过 CardTextBuilder 系统），此 tag 的值指定使用哪一套。

CardTextBuilder 在构建卡牌文本时调用 `GetAltTextIndex(entity)`（CardTextBuilder.cs 行 26-45）：
- 读取 `USE_ALTERNATE_CARD_TEXT` tag 的值
- 若值为 0：使用默认文本（第 0 套）
- 若值 > 0：使用对应的备用文本版本
- 特例：若 entity 同时有 `SUPPRESS_ALT_CARD_TEXT_FOR_OPPONENT` tag，则在对手端或 mulligan 阶段强制回退到默认文本（隐藏备用内容）

此 tag 在客户端代码中有大量 SetTag 调用——`PlayerLeaderboardPlayerOverlay` 在构建 Battlegrounds 英雄选择界面的任务奖励、英雄技能、trinket 展示时，会动态设置此 tag 以显示不同文本变体。

CARD_TAG 中 0 条记录 —— 此 tag 由运行时 UI 系统动态设置，不在 dbf 卡牌数据中预定义。

### 值的来源

运行时动态设置。主要在 UI 层通过 `SetTag(USE_ALTERNATE_CARD_TEXT, altTextIndex)` 指定要显示的文本版本。

### 生命周期

- **写入**：运行时由 UI 层设置（PlayerLeaderboardPlayerOverlay 6 处 SetTag 调用）
- **读取**：CardTextBuilder 系列在构建卡牌描述文本时读取
- **变化**：对局期间可变化——不同 UI 上下文中同一 entityDef 可被设置不同的 alt text 索引

## 代码引用

### CardTextBuilder.cs — `GetAltTextIndex()`（行：26-45）

```csharp
protected int GetAltTextIndex(Entity entity)
{
    int tag = entity.GetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT);
    if (tag == 0) { return 0; }
    if (entity.HasTag(GAME_TAG.SUPPRESS_ALT_CARD_TEXT_FOR_OPPONENT))
    {
        if (GameState.Get() != null 
            && (GameState.Get().IsMulliganPhase() || GameState.Get().IsMulliganPhasePending()))
        { return 0; }
        if (entity.GetController() != GameState.Get().GetFriendlySidePlayer())
        { return 0; }
    }
    return tag;
}
```

备用文本索引的读取入口。0=默认文本。SUPPRESS tag 可在对手端/mulligan 阶段强制回退到默认。

### AlternateCardTextCardTextBuilder.cs — 行：47

```csharp
return this.GetAlternateCardText(builtText, entityDef.GetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT));
```

ALTERNATE_CARD_TEXT 类型的 CardTextBuilder 根据 tag 值选择预定义文本模板。

### PlayerLeaderboardPlayerOverlay.cs — 6 处 SetTag 调用

包括任务奖励（行979）、英雄技能任务奖励（行1053, 1069）、trinket 1/2/heroPower（行1128, 1135, 1142）的 SetTag——动态设置 entityDef 的备用文本索引以在 leaderboard overlay 上显示定制卡牌描述。

### 消费此 tag 的 CardTextBuilder 子类

`AlternateCardTextCardTextBuilder.cs`、`AlternateCardTextWitheScriptDataCardTextBuilder.cs`、`AltTextScriptDataNum1Num2EntityPowerCardTextBuilder.cs`、`MultiAltTextScriptDataNumsCardTextBuilder.cs`、`BattlegroundsTavernSpellCardTextBuilder.cs`、`CollectionUtils.cs`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_ALT_CARD_TEXT_FOR_OPPONENT | 957 | 在 GetAltTextIndex 中联合判断——可覆盖备用文本选择 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 多个 CardTextBuilder 同时使用两者构建动态文本 |

## 值语义

**类型**：数值（文本版本索引）

| 值 | 含义 |
|----|------|
| 0 | 使用默认卡牌文本 |
| N (> 0) | 使用第 N 套备用卡牌描述文本 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 各 CardTextBuilder 子类的备用文本具体存储在 dbf 的哪个字段中 | 未在搜索范围内展开 dbf 结构分析 | 备用文本可能存储在文本扩展字段中 |
| 2 | `ALTERNATE_CARD_TEXT_WITH_SCRIPT_DATA` 类型中 script data（TAG_SCRIPT_DATA_NUM 系列）与备用文本索引如何协作 | 具体逻辑需分析各子类 BuildText 实现 | 子类在 GetAltTextIndex 之后还使用 TAG_SCRIPT_DATA_NUM 系列 tag |
