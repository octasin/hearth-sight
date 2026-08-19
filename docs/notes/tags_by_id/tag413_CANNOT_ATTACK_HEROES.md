# CANNOT_ATTACK_HEROES (413)

## 机制

从名称和 CARD_TAG 数据推断，此 tag 标记一个角色**不能攻击英雄**——只能攻击随从。在炉石中，这是一个常见的限制效果：某些随从（如冰霜元素、嘲讽随从的组合等）被设置为只能攻击敌方随从而不能攻击敌方英雄。

CARD_TAG.json 中有 41 条记录，所有记录的 tagValue 均为 1（布尔型标记）。无 isReferenceTag 记录，无 isPowerKeywordTag 记录——此 tag 作为静态属性直接在 dbf 中定义。

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag/GetTag/SetTag 调用——此 tag 仅在 `GAME_TAG.cs` 中作为枚举值定义。其核心行为逻辑（攻击目标限制的强制执行）推测在服务端处理。

### 值的来源

dbf 中 CARD_TAG.json 有 41 条记录（tagId=413），所有记录 tagValue=1。值在卡牌定义时静态设置，不是在游戏过程中动态变化。

### 生命周期

推测为静态属性——在卡牌创建时从 dbf 数据赋予，整局游戏不变化。

## 代码引用

### GAME_TAG.cs — 枚举定义（行 1001）

```csharp
// Token: 0x04010B69 RID: 68457
CANT_BE_TARGETED_BY_BATTLECRIES = 379,
// Token: 0x04010B6A RID: 68458
CANNOT_ATTACK_HEROES = 413,
// Token: 0x04010B6B RID: 68459
UNTOUCHABLE = 448,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| UNTOUCHABLE | 448 | 枚举中相邻——同为攻击/交互限制类 tag |

## 值语义

**类型**：布尔（CARD_TAG 数据确认：41 条记录，全部 tagValue=1）

| 值 | 含义 |
|----|------|
| 0 | 可以攻击英雄（推测——CARD_TAG 中无此值的记录） |
| 1 | 不能攻击英雄——只能攻击随从 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 攻击限制的强制执行逻辑 | 服务端 | 客户端可能将目标选择 UI 的逻辑也包含在内，但未找到代码 |
| 2 | tag 的值 0 是否有意义——CARD_TAG 中只有 value=1 的记录 | 无 value=0 的数据点 | 可能 0=默认行为（可攻击英雄），仅在需要限制时设置 1 |
