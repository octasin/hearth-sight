# EVIL_GLOW (401)

## 机制

从名称和 CARD_TAG 数据推断，此 tag 使卡牌显示"邪恶光芒"（Evil Glow）视觉特效——一种卡牌边框或卡面上的发光效果，通常用于标记"邪恶"阵营的卡牌或具有特殊状态的卡牌。

CARD_TAG.json 中有 27 条记录，所有记录的 tagValue 均为 1（布尔型标记）。其中 15 条记录同时带有 isPowerKeywordTag=1——表明此 tag 也作为 power 关键字使用（可能在运行时由卡牌效果动态添加/移除）。其余 12 条作为静态 dbf 属性定义。

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag/GetTag/SetTag 调用——此 tag 仅在 `GAME_TAG.cs` 中作为枚举值定义。其核心行为逻辑（视觉特效的触发和渲染）推测在客户端视觉层或服务端处理。

### 值的来源

dbf 中 CARD_TAG.json 有 27 条记录（tagId=401），全部 tagValue=1。15 条为 power 关键字（isPowerKeywordTag=1），暗示运行时 power 脚本可能设置此 tag。

### 生命周期

有两种来源：(1) 静态 dbf 属性——卡牌创建时即带有；(2) power 关键字——运行时由 power 脚本动态添加/移除。

## 代码引用

### GAME_TAG.cs — 枚举定义

```csharp
// Token: 0x04010BD2 RID: 68562
AI_ONE_SHOT_KILL,
// Token: 0x04010BD3 RID: 68563
EVIL_GLOW,
// Token: 0x04010BD4 RID: 68564
HIDE_STATS,
```

EVIL_GLOW 未显式赋值（按 C# 枚举规则自动递增为 401，从 AI_ONE_SHOT_KILL 的显式赋值推算）。枚举中邻近的 HIDE_STATS 也是视觉/UI 相关 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_STATS | 402（递增） | 枚举中相邻——同为视觉/UI 相关 tag |

## 值语义

**类型**：布尔（CARD_TAG 数据确认：27 条记录，全部 tagValue=1）

| 值 | 含义 |
|----|------|
| 0 | 无邪恶光芒特效（推测——CARD_TAG 中无此值的记录） |
| 1 | 显示邪恶光芒视觉特效 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 视觉特效的具体渲染——卡牌边框变红/紫、还是卡面有特效覆盖 | 客户端视觉层代码未找到 | 名称 "GLOW" 暗示发光效果 |
| 2 | power 关键字场景下何时添加/移除此 tag | 服务端/power 脚本 | 15 条 isPowerKeywordTag 记录暗示有动态使用 |
| 3 | "EVIL" 的具体判定标准——哪些卡牌被归类为"邪恶" | 设计层面 | 从 CARD_TAG 记录对应的具体卡牌可推断 |
