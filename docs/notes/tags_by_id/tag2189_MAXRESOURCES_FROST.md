# MAXRESOURCES_FROST (2189)

## 机制

死亡骑士冰霜符文槽位的单类型上限 tag。名称暗示它定义玩家实体上冰霜（Frost）符文槽位的最大数量。

**与客户端套牌规则的区分**：客户端套牌构建中的符文上限检查由 `DeckRule_DeathKnightRuneLimit` 执行，约束来源是 dbf `DECK_RULESET_RULE` 记录的 `MaxValue`（默认 3），而非读取本 tag：
- `HasMaxAmountOfOneRuneType`（RunePattern.cs:76-82）用 `DeckRule_DeathKnightRuneLimit.MaxRuneSlots` 判断任一符文类型是否已达单类型上限。
- `ValidateRunes()`（DeckRule_DeathKnightRuneLimit.cs:62-75）用 `this.m_maxValue`（dbf 记录值）判断三型总和是否超标。

**本 tag 与上述 dbf 规则值的关系「未确认」** —— tag 值可能镜像 MaxRuneSlots、可能独立存在、也可能在客户端代码覆盖不到的路径中被服务端消费。客户端无 `GetTag(MAXRESOURCES_FROST)` 调用。

客户端完全不接触此 tag —— 套牌验证和符文 UI 读取的是 `COST_FROST`（2197，卡牌上标定的符文消耗，dbf 静态数据）。

### 值的来源

服务端设定。CARD_TAG.json 中搜索 tagId 2188-2195 均为零条记录，不在任何卡牌的静态数据中。

### 生命周期

- **写入**：服务端执行。写入时机「未确认」—— 可能是对局开始时一次性设定，也可能在对局中被卡牌效果动态修改（类比：`MAXRESOURCES`（176，法力水晶上限）在客户端存在被动态修改的路径，如 Wild Growth 效果；但客户端无代码表明符文上限有类似机制）。
- **读取**：客户端不读取。服务端可能在符文槽位管理中使用，但客户端无法观测。
- **变化**：「未确认」。客户端无代码表明此 tag 在对局中会发生变化。

## 代码引用

搜索范围：Assembly-CSharp 的 4093 个 .cs 文件中搜索 `MAXRESOURCES_FROST`、`= 2189` 的 `HasTag` / `GetTag` / `SetTag` 调用，**客户端未找到任何消费代码**。此 tag 仅出现在枚举定义中：

### GAME_TAG.cs — 枚举定义（行：127）
```csharp
MAXRESOURCES_FROST,
```

上下文：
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

枚举中 2188-2191 对应 Blood / Frost / Unholy / Death 四种符文的容量上限。此 tag 在客户端未曾通过名称或 ID 被引用。

**与客户端检查路径的对比**：客户端上限检查使用的是 dbf 规则值而非本 tag 值 —— 详见关联 tag 节。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAXRESOURCES_BLOOD | 2188 | 同族：血符文槽位上限 tag（同为纯服务端） |
| MAXRESOURCES_UNHOLY | 2190 | 同族：邪符文槽位上限 tag（同为纯服务端） |
| MAXRESOURCES_DEATH | 2191 | 同族：Death 符文槽位上限 tag（同为纯服务端；客户端 RunePattern 不含 Death 类型，Death 在客户端符文系统中无角色，「未确认」其服务端用途） |
| RESOURCES_FROST | 2193 | 同名配对：当前可用冰符文数量 tag（同为纯服务端，客户端无消费代码；与本 tag 是否构成上限/当前量配对「未确认」） |
| RESOURCES_BLOOD | 2192 | 同名配对：当前可用血符文数量 |
| RESOURCES_UNHOLY | 2194 | 同名配对：当前可用邪符文数量 |
| RESOURCES_DEATH | 2195 | 同名配对：当前可用 Death 符文数量 |
| COST_FROST | 2197 | 客户端使用：卡牌冰符文消耗（dbf 静态值），`EntityBase.GetFrostCost()` 读取 |
| COST_BLOOD | 2196 | 客户端使用：卡牌血符文消耗 |
| COST_UNHOLY | 2198 | 客户端使用：卡牌邪符文消耗 |
| MAXRESOURCES | 176 | 命名类比：法力水晶上限 tag（同为纯服务端，客户端无消费代码） |

### 客户端符文检查代码（使用 dbf 规则值或 COST_* tag，非本 tag）

**DeckRule_DeathKnightRuneLimit.cs** — 构造函数（行：8-11）及 `MaxRuneSlots` 声明（行：78）
```csharp
public DeckRule_DeathKnightRuneLimit(DeckRulesetRuleDbfRecord record)
    : base(DeckRule.RuleType.DEATHKNIGHT_RUNE_LIMIT, record)
{
    DeckRule_DeathKnightRuneLimit.MaxRuneSlots = record.MaxValue;
}

public static int MaxRuneSlots = 3;
```

`MaxRuneSlots` 的默认值 3 在构造函数中被 dbf `DECK_RULESET_RULE.MaxValue` 覆盖。「未确认」dbf 中 `MaxValue` 的实际存储值是否为 3，或是否可能随游戏版本变化。

**RunePattern.cs** — `HasMaxAmountOfOneRuneType`（行：76-82）
```csharp
public bool HasMaxAmountOfOneRuneType
{
    get
    {
        return this.Blood == DeckRule_DeathKnightRuneLimit.MaxRuneSlots
            || this.Frost == DeckRule_DeathKnightRuneLimit.MaxRuneSlots
            || this.Unholy == DeckRule_DeathKnightRuneLimit.MaxRuneSlots;
    }
}
```

此属性将 `MaxRuneSlots`（dbf 规则值）作为单类型上限，与本 tag 无关 —— 它比较的是 RunePattern 中各类型的已用槽位数，而非读取 `GetTag(MAXRESOURCES_FROST)`。

**DeckRule_DeathKnightRuneLimit.cs** — `ValidateRunes()`（行：62-75）
```csharp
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
        reason = new RuleInvalidReason("GLUE_COLLECTION_INCOMPATIBLE_RUNES", 0, false);
        return false;
    }
    return true;
}
```

总额约束通过 `this.m_maxValue`（继承自 `DeckRule`，来自 dbf 记录）传给 `CanAddRunes()`。与本 tag 无关。

**EntityBase.cs** — `GetFrostCost()`（行：834-837）
```csharp
public int GetFrostCost()
{
    return this.GetTag(GAME_TAG.COST_FROST);
}
```

客户端读的是 `COST_FROST`（2197，卡牌符文消耗），而非 `MAXRESOURCES_FROST`。

## 值语义

**类型**：数值

以下取值基于游戏规则推断（DK 套牌中单类型符文槽位可以是 0-3 个），而非直接观测 tag 运行时值：

| 值 | 含义 |
|----|------|
| 0 | 无冰霜符文槽位 |
| 1 | 1 个冰霜符文槽位 |
| 2 | 2 个冰霜符文槽位 |
| 3 | 3 个冰霜符文槽位 |

值域是否仅限 0-3、「未确认」—— 客户端无代码读取或写入此 tag，无法验证服务端是否会为对局效果设置其他值。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 运行时值与 dbf `MaxRuneSlots`（=3）的关系 | 服务端逻辑 | 客户端用 dbf 值做组牌验证，服务端是否另有消费路径未知 |
| 2 | 写入时机（开局一次性 vs 对局中可变化） | 服务端逻辑 | `MAXRESOURCES`（176）可被动态修改，但符文上限无类似客户端证据 |
| 3 | 与 `RESOURCES_FROST`（2193）是否构成上限/当前量配对 | 服务端逻辑 | 法力水晶的 `MAX`/`RESOURCES` 配对模式未经客户端代码验证 |
| 4 | 值域是否仅限 0-3 | 服务端逻辑 | 基于游戏规则推断，服务端可能设置其他值 |
| 5 | `DECK_RULESET_RULE.MaxValue` 实际存储值及跨版本变化 | dbf 未直接验证 | 代码默认值 3，dbf 记录可覆盖 |
