# LOCK_VISUAL_STATE (4415)

## 机制

LOCK_VISUAL_STATE 是一个服务端 tag，名称暗示其与锁定视觉状态（Lock Visual State）相关，可能用于控制实体的视觉状态锁定。

CARD_TAG 中无任何记录（0 条）。游戏字符串（GLOBAL.txt）中无对应定义。

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端仅找到 GAME_TAG.cs 中的枚举定义（第 1507 行），未找到任何 HasTag / GetTag / SetTag 调用。

### 值的来源

CARD_TAG 中无记录。值可能来自运行时设置。

### 生命周期

服务端 tag，具体生命周期不可观察。

## 代码引用

### GAME_TAG.cs — 枚举定义（行 1507）
```csharp
LOCK_VISUAL_STATE,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## 关联 tag

无已知关联 tag。

## 值语义

**类型**：未知（CARD_TAG 中无数据）

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 的具体功能 | 0 CARD_TAG 记录 + 0 客户端消费代码 + 0 游戏字符串 | 名称 "LOCK_VISUAL_STATE" 暗示与锁定视觉状态相关 |
| 2 | 值的类型和语义 | 无任何数据源提供信息 | — |
