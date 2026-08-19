# TURN (20)

## 机制

当前对局的回合数，从 1 开始计数。TURN 是炉石最基础的游戏状态 tag 之一，挂载在 `GameEntity` 上，代表"这是第几回合"。

TURN 的值驱动大量游戏机制：
- **法力水晶**：每回合获得的水晶数通常等于 TURN 值（上限 10）
- **疲劳伤害**：疲劳伤害值基于 TURN 递增
- **"第 X 回合后"效果**：许多卡牌效果在达到特定回合数后触发
- **先手/后手判定**：结合 RESOURCES_USED 等判断
- **AI 调试**：AIDebugDisplay 读取当前回合展示调试信息
- **冒险模式脚本**：大量冒险关卡的 Boss AI 根据 TURN 值决定行为
- **语音播报**：VoPlaybackHandler 根据回合数触发相应语音

### 消费端分布

TURN 的读取代码广泛分布于：
- **GameEntity / GameState**（~7 处）：核心游戏状态中的回合查询
- **冒险 Dungeon 脚本**（~30+ 个文件）：Boss AI 和关卡逻辑根据回合数控制行为
- **佣兵模式 MissionEntity**（~6 个文件）：佣兵任务的回合控制
- **新手教程**（Tutorial_Fight_001/002, TB_BaconShop_Tutorial）：教程的回合流程
- **AIDebugDisplay**：AI 调试器
- **VoPlaybackHandler**：语音播报

### 有效回合计算

部分冒险逻辑计算"有效回合"（排除额外回合）：

```csharp
int num = base.GetTag(GAME_TAG.TURN) - GameState.Get().GetGameEntity().GetTag(GAME_TAG.EXTRA_TURNS_TAKEN_THIS_GAME);
```

### 值的来源

服务端在回合切换时递增。CARD_TAG 中无记录（0 条）——此 tag 为运行时状态值，不在 dbf 中预定义。

### 生命周期

- **写入**：推测服务端在每个回合开始时递增 GameEntity 上的 TURN 值
- **读取**：客户端通过 `GetTag(GAME_TAG.TURN)` 获取当前回合数
- 对局中单调递增，从 1 开始，无上限（理论上可超过 89，如特殊 BOSS 战）

## 代码引用

### GAME_TAG.cs — enum 定义（行 29）
```csharp
// Token: 0x04010984 RID: 67972
TURN = 20,
```

### GameEntity.cs — 核心读取（行 600, 604, 661, 686, 779）
```csharp
// GameEntity 中多处读取 TURN 判断回合相关逻辑
int turn = base.GetTag(GAME_TAG.TURN);
```
GameEntity 是 TURN 的主要宿主实体，核心游戏逻辑在此读取。

### GameState.cs — 游戏状态读取（行 570, 1491, 1495）
```csharp
int turn = this.GetGameEntity().GetTag(GAME_TAG.TURN);
```
GameState 通过 GameEntity 间接读取回合数。

### DRGA_Evil_Fight_11.cs — 有效回合计算（行 327）
```csharp
int num = base.GetTag(GAME_TAG.TURN) - GameState.Get().GetGameEntity().GetTag(GAME_TAG.EXTRA_TURNS_TAKEN_THIS_GAME);
```
有效回合 = 当前回合 - 额外回合数。这是冒险 Boss 逻辑中计算"实际回合"的标准模式。

### AIDebugDisplay.cs — AI 调试（行 68）
```csharp
int currentTurn = gameState.GetGameEntity().GetTag(GAME_TAG.TURN);
```
AI 调试界面读取当前回合数展示。

### MissionEntity.cs — 佣兵任务（行 77, 90, 298）
```csharp
int turn = base.GetTag(GAME_TAG.TURN);
```
佣兵模式的任务 Entity 读取回合数控制任务进度。

### 冒险 Dungeon 脚本 — Boss AI 回合控制（30+ 文件示例）
```csharp
// 典型模式：在特定回合触发特殊行为
int turn = base.GetTag(GAME_TAG.TURN);
if (turn == 1) { /* 第一回合特殊逻辑 */ }
if (turn >= 5) { /* 第五回合后启用额外机制 */ }
```
大量冒险关卡脚本（BoH_*_Dungeon、BOM_*_Dungeon、TB_*_Dungeon 等）使用此模式。

### Tutorial_Fight_001.cs — 教程回合控制（行 180, 193, 201, 238, 244, 274, 286, 293）
```csharp
int turn = base.GetTag(GAME_TAG.TURN);
```
新手教程中 TURN 是流程控制的核心——教程的每一步都由回合数驱动。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXTRA_TURNS_TAKEN_THIS_GAME | 548 | 额外回合数——有效回合 = TURN - EXTRA_TURNS_TAKEN_THIS_GAME |
| IS_CURRENT_TURN_AN_EXTRA_TURN | 547 | 标记当前回合是否为额外回合 |
| NUM_CARDS_PLAYED_THIS_TURN | 269 | 每回合重置的计数器——本回合已打出的卡牌数 |
| NUM_ATTACKS_THIS_TURN | 297 | 每回合重置的计数器——本回合已攻击次数 |
| RESOURCES_USED | 25 | 本回合已使用的法力水晶 |
| TURN_START | 8 | 回合开始标记——TURN 切换时触发 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 1 | 第 1 回合（先手方的第一个回合） |
| 2 | 第 2 回合 |
| N | 第 N 回合 |

CARD_TAG 中无记录。值由服务端运行时管理，客户端只读。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | TURN 递增的具体代码路径——服务端哪个方法负责递增 | 所有客户端代码（47 个文件的 ~50 处引用）都是读取端 | GetTag 调用在客户端，递增逻辑推测在服务端回合管理器中 |
