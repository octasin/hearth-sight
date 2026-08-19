# BUILDING_UP (3016)

## 机制

BUILDING_UP 的功能在客户端代码中不可验证。从 tag 名称（"逐步构建"）推断，可能与某种递增/累积机制相关——例如随从逐步增强、资源逐步累积等。

CARD_TAG 中无记录，GLOBAL.txt 中无关键字定义。此 tag 仅在 GAME_TAG.cs 枚举中出现，功能、使用场景、值类型均未确认。

在枚举中，此 tag 位于 `EXTRA_TURNS_SPELL_OVERRIDE = 3465` 和 `TUTORIAL_TARGET_OPPONENT_ANIM = 3192` 之间，但这些相邻 tag 的系统归属差异较大，无法从中推断 BUILDING_UP 的系统归属。

### 值的来源

**未确认**。无 dbf 记录，可能是运行时动态 tag。

### 生命周期

**未确认**。

## 代码引用

客户端未找到 HasTag/GetTag/SetTag 调用。

### GAME_TAG.cs — 枚举定义（行：1977）

```csharp
// Token: 0x04010D52 RID: 68946
BUILDING_UP = 3016,
```

## 关联 tag

无明确关联 tag——枚举上下文中的相邻 tag（EXTRA_TURNS_SPELL_OVERRIDE=3465、TUTORIAL_TARGET_OPPONENT_ANIM=3192）与 BUILDING_UP 的系统归属无明确关系。

## 值语义

**类型**：未确认
**CARD_TAG 记录数**：0 条（脚本查询确认）

| 值 | 含义 |
|----|------|
| ? | 功能未确认 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 的功能 | 客户端代码无消费端代码，CARD_TAG 无记录，GLOBAL.txt 无定义 | tag 名称"逐步构建"仅为命名推断 |
| 2 | 值的类型和范围 | 无数据 | — |
| 3 | 值的来源和生命周期 | 无数据 | — |
