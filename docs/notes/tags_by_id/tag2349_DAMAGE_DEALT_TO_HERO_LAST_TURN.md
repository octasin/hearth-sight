# DAMAGE_DEALT_TO_HERO_LAST_TURN (2349)

## 机制

记录上一回合中对英雄造成的伤害量。在 Assembly-CSharp 的 4093 个 .cs 文件中，仅找到 enum 定义（GAME_TAG.cs:175），无任何 HasTag / GetTag / SetTag 调用。读写的具体逻辑完全在服务端。

以下关键细节无法从客户端代码确定，归入未确认汇总：
- 挂载在哪个实体上（Player / Game / 其他）
- "上一回合"指谁的回合、"对英雄造成伤害"中英雄和伤害来源的相对视角
- 哪些卡牌/效果消费此 tag

### 值的来源

服务端运行时动态设置。不来自 dbf 静态数据——CARD_TAG 中 0 条记录（`_query_card_tag.py 2349 --ref-stats` 返回空）。具体的写入时机（回合结束时 / 伤害事件触发时）无法从客户端代码确定。

### 生命周期

客户端无读写代码，生命周期完全由服务端控制。以下事项均无法从客户端代码验证，归入未确认汇总：写入时机、读取时机、值是否跨回合变化及覆盖方式、对局开始时的初始值。

## 代码引用

### GAME_TAG.cs — enum 定义（行：175）
```csharp
DAMAGE_DEALT_TO_HERO_LAST_TURN = 2349,
```

仅此一条 enum 定义。在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。此 tag 的读写逻辑完全在服务端。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_CARDS_PLAYED_THIS_TURN | 269 | 同为回合级计数器，但统计的是本回合而非上一回合 |
| NUM_MINIONS_PLAYED_THIS_TURN | — | 同上，回合级计数器组 |
| NUM_CARDS_DRAWN_THIS_TURN | — | 同上 |
| NUM_FRIENDLY_MINIONS_THAT_DIED_THIS_TURN | 398 | 同上 |
| NUM_FRIENDLY_MINIONS_THAT_ATTACKED_THIS_TURN | 417 | 同上 |
| EXTRA_ATTACKS_THIS_TURN | 444 | 同上 |
| LETTUCE_ABILITY_USED_LAST_TURN | 1807 | 同含 `LAST_TURN`，但属于佣兵模式，与本 tag 无直接交互 |

以上 THIS_TURN 系列 tag 与本 tag 同属"回合级统计计数器"这一结构类别，但均为 `THIS_TURN`（当前回合），而本 tag 是 `LAST_TURN`（上一回合）。枚举中不存在 `DAMAGE_DEALT_TO_HERO_THIS_TURN` 这一对应 tag。

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 上一回合未对英雄造成伤害 |
| N (N > 0) | 上一回合对英雄造成了 N 点伤害 |

tag 名含 `DAMAGE_DEALT`（造成的伤害），语义上应为非负值。但无法从客户端代码验证服务端是否对负值有防御逻辑。值域上限无法从客户端代码确定。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 挂载在哪个实体上 | 客户端无 HasTag/GetTag 调用 | GAME_TAG 枚举中与英雄相关的 tag 通常挂在 Player 实体上，但无法确认 |
| 2 | 视角归属："上一回合"指谁的回合、"对英雄造成伤害"中英雄与伤害来源的相对关系 | 客户端无消费代码 | tag 名含 `HERO`，推测每个 Player 各有一个实例，分别记录自己的英雄受到的伤害 |
| 3 | 哪些卡牌/效果读取此 tag | 客户端无 HasTag/GetTag 调用，消费逻辑在服务端 | 无法从客户端代码确定 |
| 4 | 写入时机（回合结束时 / 每次伤害事件触发时） | 客户端无 SetTag 调用，写入逻辑在服务端 | tag 名含 `LAST_TURN`，暗示以回合为单位统计，但粒度无法确认 |
| 5 | 对局首回合的值 | 客户端无初始化代码 | 无上一回合时推测为 0，但初始值设定逻辑在服务端 |
| 6 | 值是否可能为负 | 客户端无读写代码 | tag 名含 `DAMAGE_DEALT`，语义上为非负；服务端是否对负值有防御逻辑未知 |
| 7 | 是否存在 `DAMAGE_DEALT_TO_HERO_THIS_TURN` 对应的当前回合版本 | 客户端 GAME_TAG.cs 枚举中不存在 | 枚举中仅此一个伤害量 LAST_TURN tag，无同类 THIS_TURN 版本 |
