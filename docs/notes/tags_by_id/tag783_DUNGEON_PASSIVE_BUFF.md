# DUNGEON_PASSIVE_BUFF (783)

## 机制

地下城被动 Buff 关键字。挂载在被动宝藏/祝福卡牌上，标记该效果为在整个地下城冒险流程中持续生效的被动效果。

在地下城模式中，玩家在击败某些 Boss 后可以选择"被动宝藏"——这类奖励不是一张可打出的牌，而是一个贯穿整轮冒险始终的全局 Buff。（推断：典型效果如"所有随从 +1/+1""英雄技能减费"等来自游戏知识，无客户端代码或 dbf 直接验证。）

游戏字符串中，此 tag 关联的关键字为 `GLOBAL_KEYWORD_PASSIVE` = "Passive"，文本描述为 "A permanent effect for the current run."。此外还有 `GLOBAL_KEYWORD_IS_HERO_PASSIVE` = "Passive"（英雄被动），说明被动效果系统分为卡牌被动和英雄被动两种类型。但 `IS_HERO_PASSIVE` 在 GAME_TAG.cs 枚举和 Assembly-CSharp 代码中均未找到对应项，可能仅作为字符串关键字存在而无独立的 GAME_TAG。

此 tag 标记这些被动效果卡牌，使其在 UI 上展示为被动类型，并在游戏中持续生效。

### 值的来源

dbf 中静态设置——CARD_TAG 查询返回 228 张卡牌设置此 tag，值均为 1。这是使用广泛的 tag，覆盖了大部分地下城被动宝藏。

### 生命周期

对局开始前由服务端从 dbf 加载，贯穿整局游戏不变。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，未找到对 GAME_TAG.DUNGEON_PASSIVE_BUFF 的 HasTag/GetTag/SetTag 调用。被动 Buff 的判断和应用逻辑在服务端。

### GAME_TAG.cs — 枚举定义（行：1027）
```csharp
DUNGEON_PASSIVE_BUFF = 783,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TREASURE | 557 | 基础宝藏标记——被动 Buff 是一种特殊类型的宝藏，许多被动 Buff 牌同时带有 TREASURE tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非地下城被动 Buff |
| 1 | 地下城被动 Buff——全局持续生效的被动效果 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | DUNGEON_PASSIVE_BUFF 与 IS_HERO_PASSIVE 之间的区分逻辑 | 服务端逻辑，客户端代码不可得 | 游戏字符串中两者共用 "Passive" 关键字但有不同的 KEYWORD tag（PASSIVE vs IS_HERO_PASSIVE） |
| 2 | 被动 Buff 的全局生效机制——如何确保效果在整个冒险中持续 | 服务端逻辑 | 228 张卡牌设置此 tag，说明使用广泛 |
