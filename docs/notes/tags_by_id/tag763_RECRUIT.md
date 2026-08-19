# RECRUIT (763)

## 机制

招募（Recruit）关键字。挂载在卡牌实体上，标记该卡拥有招募效果——打出后从己方牌库中搜索符合条件的随从，将其直接召唤到战场上。

招募是"狗头人与地下世界"扩展包引入的关键字（从相邻枚举 LOOT_CARD_1 推断 LOOT 关联）。与其他拉牌库效果不同，招募是一个正式的关键字（keyword），游戏字符串中定义为 `GLOBAL_KEYWORD_RECRUIT` = "Recruit"。（推断：招募的具体筛选条件——如限定攻击力、法力值消耗等——由各卡牌的 Power 脚本决定，但此推断无客户端代码验证。）

客户端 `PlayErrors.cs` 中存在 `REQ_TARGET_SILVER_HAND_RECRUIT` 打出条件（PLAY_REQ）错误信息，但这属于打出条件系统，不是对 GAME_TAG.RECRUIT 的 HasTag/GetTag/SetTag 调用。

### 值的来源

dbf 中静态设置——CARD_TAG 查询返回 16 张卡牌设置此 tag，值均为 1，且全部 `isReferenceTag = 1`（表示此 tag 作为引用链接到别处，通常是链接到 keyword 定义）。服务端读取此 tag 后触发招募逻辑。

### 生命周期

从 dbf 加载后贯穿对局全程不变。招募效果本身由服务端 PowerTask 系统处理，此 tag 仅作为关键字标记。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，未找到对 GAME_TAG.RECRUIT 的 HasTag/GetTag/SetTag 调用。

### GAME_TAG.cs — 枚举定义（行：665）
```csharp
RECRUIT = 763,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOOT_CARD_1 | 764 | 相邻枚举 ID，同为"狗头人"（LOOT）系列的 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非招募牌 |
| 1 | 招募牌——打出后从牌库拉随从（具体筛选条件由 Power 脚本决定） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 招募效果的具体服务端逻辑——如何筛选符合条件的随从、是否存在通用筛选模板 | 服务端逻辑，客户端代码不可得 | 16 张卡牌在 dbf 中设置此 tag，具体筛选由各卡牌的 Power 脚本决定 |
| 2 | isReferenceTag=1 的具体含义——是链接到 KEYWORD_TEXT dbf 表还是其他系统 | dbf 数据结构未在客户端代码中体现 | 16 条 CARD_TAG 记录全部 isReferenceTag=1 |
