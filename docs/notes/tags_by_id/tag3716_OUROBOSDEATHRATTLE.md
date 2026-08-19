# OUROBOSDEATHRATTLE (3716)

## 机制

OUROBOSDEATHRATTLE 是一个服务端 tag，名称暗示其与衔尾蛇（Ouroboros）的亡语（Deathrattle）效果相关。

CARD_TAG 中无任何记录（0 条）。这意味着该 tag 不在 dbf 卡牌数据中静态定义，是纯运行时 tag。

在游戏字符串（GLOBAL.txt）中未找到 OUROBOSDEATHRATTLE 或 OUROBOS 的定义。

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端仅找到 GAME_TAG.cs 中的枚举定义（第 1995 行），未找到任何 HasTag / GetTag / SetTag 调用。

### 值的来源

CARD_TAG 中无记录。值可能来自运行时 power 脚本或服务端逻辑。0 条记录排除了静态 dbf 定义。

### 生命周期

纯运行态 tag。具体设置和消费时机在客户端完全不可观察。

## 代码引用

### GAME_TAG.cs — 枚举定义（行 1995）
```csharp
OUROBOSDEATHRATTLE = 3716,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## 关联 tag

无已知关联 tag。

## 值语义

**类型**：未知（CARD_TAG 中无数据，无法推断类型或值域）

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 的具体功能 | 0 CARD_TAG 记录 + 0 客户端消费代码 + 0 游戏字符串 | 名称 "OUROBOSDEATHRATTLE" 暗示与衔尾蛇亡语相关 |
| 2 | 值的类型、语义、取值范围 | 无任何数据源提供信息 | 排除静态 dbf 定义 |
| 3 | 何时设置、由谁消费 | 客户端代码不可得 | 可能是服务端 tag 或 power 脚本 tag |
