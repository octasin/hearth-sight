# MAXRESOURCES_DEATH (2191)

## 机制

此 tag 是 Death Knight 符文系统四个资源上限 tag 之一，与 `MAXRESOURCES_BLOOD` (2188)、`MAXRESOURCES_FROST` (2189)、`MAXRESOURCES_UNHOLY` (2190) 在 GAME_TAG.cs 中连续排列，各自约束一种 DK 符文类型的牌组携带上限。

DK_RUNE_LIST.json 定义了四种符文类型（值 0/1/2/3），与四个 MAXRESOURCES tag 一一对应。但客户端 `RunePattern` 结构体仅追踪三种（鲜血/冰霜/邪恶），对应三枚 `COST_BLOOD` (2196)、`COST_FROST` (2197)、`COST_UNHOLY` (2198) tag——客户端通过读取这三枚 tag 获取单卡的符文消耗。第四种符文类型（死亡）的语义及客户端可见性未确认。<!-- 未确认 -->

整个 MAXRESOURCES 族（2188–2191）在客户端 Assembly-CSharp 的 4093 个 .cs 文件中均无 HasTag/GetTag/SetTag 调用。客户端通过另一套机制——`DeckRule_DeathKnightRuneLimit` + dbf 记录——而非通过这些 MAXRESOURCES tag 来校验牌组符文上限。因此，无论这些 tag 取值为何，对客户端行为无任何可观测影响。

### 值的来源

CARD_TAG.json 中未找到 ID 2188–2191 的任何记录。这些 tag 的值不由客户端 dbf 静态赋值。<!-- 未确认 -->

### 生命周期

客户端全量源码中不读取、不写入这四枚 tag。其生命周期完全在客户端视野之外。<!-- 未确认 -->

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索 `MAXRESOURCES_DEATH` 及 ID `2191`，未找到 HasTag/GetTag/SetTag 调用。同组另外三枚 tag（2188–2190）搜索结果相同。

### GAME_TAG.cs — 枚举定义（行：131）
```csharp
// Token: 0x040109B4 RID: 68020
MAXRESOURCES_BLOOD = 2188,
// Token: 0x040109B5 RID: 68021
MAXRESOURCES_FROST,
// Token: 0x040109B6 RID: 68022
MAXRESOURCES_UNHOLY,
// Token: 0x040109B7 RID: 68023
MAXRESOURCES_DEATH,
```
DK 符文资源上限四 tag，枚举隐式递增 ID 为 2188–2191。

### RunePattern.cs — `RunePattern(EntityBase)`（行：94–104）
```csharp
public RunePattern(EntityBase entityBase)
{
    this = default(RunePattern);
    if (entityBase == null)
    {
        return;
    }
    this.Blood = entityBase.GetTag(GAME_TAG.COST_BLOOD);
    this.Frost = entityBase.GetTag(GAME_TAG.COST_FROST);
    this.Unholy = entityBase.GetTag(GAME_TAG.COST_UNHOLY);
}
```
客户端构造 RunePattern 时读取的是 `COST_BLOOD` / `COST_FROST` / `COST_UNHOLY` 三枚 tag（2196–2198），而非任何 MAXRESOURCES tag。RunePattern 结构体仅定义三个字段（`m_blood` / `m_frost` / `m_unholy`），`ValidRuneTypes` 数组长度为 3，不包含"死亡"类型。

### DeckRule_DeathKnightRuneLimit.cs — 牌组符文校验（行：8–10, 62–74, 78）
```csharp
public DeckRule_DeathKnightRuneLimit(DeckRulesetRuleDbfRecord record)
    : base(DeckRule.RuleType.DEATHKNIGHT_RUNE_LIMIT, record)
{
    DeckRule_DeathKnightRuneLimit.MaxRuneSlots = record.MaxValue;
}

private bool ValidateRunes(RunePattern runesToAdd, RunePattern validRunes,
    out RuleInvalidReason reason)
{
    reason = null;
    if (!runesToAdd.HasRunes)
    {
        return true;
    }
    if (!validRunes.CanAddRunes(runesToAdd, this.m_maxValue))
    {
        reason = new RuleInvalidReason(
            "GLUE_COLLECTION_INCOMPATIBLE_RUNES", 0, false);
        return false;
    }
    return true;
}

public static int MaxRuneSlots = 3;
```
客户端通过 `DeckRule_DeathKnightRuneLimit` + `DeckRulesetRuleDbfRecord` 获取符文上限值，而非读取 GAME_TAG 中的 MAXRESOURCES 族。`MaxRuneSlots` 默认为 3，可被 dbf 记录覆盖。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAXRESOURCES_BLOOD | 2188 | 同组——鲜血符文上限 |
| MAXRESOURCES_FROST | 2189 | 同组——冰霜符文上限 |
| MAXRESOURCES_UNHOLY | 2190 | 同组——邪恶符文上限 |
| COST_BLOOD | 2196 | 客户端实际读取的鲜血符文消耗 tag |
| COST_FROST | 2197 | 客户端实际读取的冰霜符文消耗 tag |
| COST_UNHOLY | 2198 | 客户端实际读取的邪恶符文消耗 tag |

## 值语义

**类型**：数值

客户端 4093 个 .cs 文件中无任何代码路径读取此 tag 的值。即使服务端赋予了一个值，对当前版本的客户端行为无任何影响——客户端完全不感知该 tag 的存在。

同组四枚 tag（2188–2191）在此特征上完全一致。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | Death 符文类型是否实际存在于服务端 | 服务端逻辑 | DK_RUNE_LIST.json 定义 4 种（值 0-3），但客户端 RunePattern 仅追踪 3 种 |
| 2 | 若 Death 符文未启用，同组 8 个 tag（2188–2195）是否均为设计残留 | 服务端逻辑 | MAXRESOURCES 族 + RESOURCES 族在客户端均无消费代码 |
| 3 | COST_* 族（2196–2198）是否在 COST 侧有 DEATH 对应 tag | 枚举可查但语义未知 | GAME_TAG.cs 中 2199+ 的枚举项可验证是否存在 COST_DEATH |
| 4 | MAXRESOURCES 族与 COST_* 族在服务端是否有交互 | 服务端逻辑 | 客户端用不同机制替代（DeckRule 用 dbf，COST 用 GetTag） |
| 5 | tag 值是否可由 dbf 表之外的来源赋值（如服务端下发） | 服务端逻辑 | CARD_TAG.json 无记录，未检查其他 dbf 表 |
| 6 | MAXRESOURCES 族是否为旧方案、已被 DeckRule + dbf 替代 | 设计意图 | 客户端完全不用 MAXRESOURCES tag |
