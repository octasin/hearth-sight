# MAXRESOURCES_UNHOLY (2190)

> **Tier 2** — **三无 tag** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

本文件中「未确认」标记表示该信息在当前可用的客户端源码（Assembly-CSharp 4093 个 .cs 文件）和 dbf-exports（201 个 JSON 文件）中无法查证。

## 机制

死亡骑士玩家实体的邪符文槽位数量上限（服务端 tag）。定义对局中该玩家最多可同时激活的邪符文数量。

死亡骑士符文系统在客户端由两层约束构成：
- **单类型上限**：MAXRESOURCES_BLOOD / MAXRESOURCES_FROST / MAXRESOURCES_UNHOLY / MAXRESOURCES_DEATH 分别定义各类型的最大槽位数。这组 tag 在客户端 C# 中无任何消费代码，仅服务端在对局中管理符文资源时读取。
- **总计上限**：客户端套牌构建由 `DeckRule_DeathKnightRuneLimit`（C# 类，继承 `DeckRule`）强制三类符文（血/冰/邪）之和不超过 `MaxRuneSlots`。`MaxRuneSlots` 是静态 int 字段，默认值 3，在构造函数中由 dbf `DECK_RULESET_RULE` 记录的 `m_maxValue` 字段覆盖。

两层约束是不同维度的——MAXRESOURCES_UNHOLY 限制"邪符文单独能有多少个"，MaxRuneSlots 限制"三种符文加起来不能超过多少"。一个套牌可能有 1 血 1 冰 1 邪（满足总计 ≤3），但对局中 MAXRESOURCES_UNHOLY 可能被服务端设为 2，只允许同时激活 2 个邪符文。

客户端套牌验证和符文 UI **不读取此 tag**。客户端使用 `COST_UNHOLY`（2198）——通过 `EntityBase.GetUnholyCost()` 和 `RunePattern` 读取——表示卡牌所需的邪符文消耗量。`MAXRESOURCES_UNHOLY`（上限）与 `COST_UNHOLY`（消耗）是完全不同的概念：前者是玩家拥有的符文槽位上限，后者是单张卡牌所需的符文数量。

MAXRESOURCES / RESOURCES 命名模式在游戏中有已知先例：`MAXRESOURCES`（176，法力水晶上限）与 `RESOURCES`（26，当前法力水晶）配对使用——RESOURCES 值受 MAXRESOURCES 值约束。`MAXRESOURCES_UNHOLY` 与 `RESOURCES_UNHOLY`（2194）沿用了同一命名模式，推断也是上限-当前值的约束关系，但服务端的具体交互逻辑（每回合重置到上限、逐步恢复、还是仅在初始时设定）客户端代码中无法确认「未确认」。

Death 类型（MAXRESOURCES_DEATH 2191 / RESOURCES_DEATH 2195 / COST_DEATH 2199）在 GAME_TAG 枚举中存在，但客户端 `RunePattern.ValidRuneTypes` 仅含血/冰/邪三种（长度为 3 的 `RuneType[]`），`EntityBase` 也无 `GetDeathCost()` 方法。全量搜索 Assembly-CSharp 中 `RT_DEATH` 字符串，零匹配——Death 符文类型在客户端 C# 中无任何引用。Death 符文在客户端符文系统中完全不参与套牌验证和 UI 渲染；其枚举存在的设计意图（服务端专属机制、预留字段、或废弃功能）无法从客户端代码中确认「未确认」。

### 值的来源

服务端在对局开始时设定。搜索范围与结果：
- dbf-exports 全部 201 个 JSON 文件，**字符串搜索** `MAXRESOURCES`：零匹配
- dbf-exports 全部 201 个 JSON 文件，**数字 ID 搜索** `"m_tagId": 2190` 和 `"tag": 2190`：零匹配
- Assembly-CSharp 全部 4093 个 .cs 文件，`HasTag` / `GetTag` / `SetTag` 对 `MAXRESOURCES_UNHOLY` / tag ID `= 2190` 的调用：零匹配

此 tag 不存在于任何 dbf asset 中，也不在客户端 C# 中有任何初始化或读写代码。默认值的来源（服务端硬编码、服务端配置表、或运行时 power 脚本设定）无法从客户端数据源确认「未确认」。

### 生命周期

- **写入**：服务端在对局开始时初始化。具体默认值和触发时机客户端代码中无法确认「未确认」。
- **读取**：服务端在对局中管理符文资源时读取。MAX 与 RESOURCES 的具体交互方式（每回合重置到 MAX 还是逐步恢复、花费符文时是否只减 RESOURCES 不动 MAX）是服务端逻辑，客户端代码中无相关信息「未确认」。
- **对局中是否会变化**：客户端代码中无任何写入此 tag 的逻辑，无法确认是否有对局内效果（如卡牌战吼、aura）会在服务端动态修改此值「未确认」。
- **客户端不参与读写**：客户端套牌构建和符文 UI 使用 `COST_UNHOLY`（2198）而非此 tag。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索 `MAXRESOURCES_UNHOLY` 和 `= 2190` 的 `HasTag` / `GetTag` / `SetTag` 调用，客户端未找到任何消费代码。此 tag 仅出现在枚举定义中：

### GAME_TAG.cs — 枚举定义（行：123-131）
```csharp
MAXRESOURCES = 176,
// Token: 0x040109B4 RID: 68020
MAXRESOURCES_BLOOD = 2188,
// Token: 0x040109B5 RID: 68021
MAXRESOURCES_FROST,
// Token: 0x040109B6 RID: 68022
MAXRESOURCES_UNHOLY,
// Token: 0x040109B7 RID: 68023
MAXRESOURCES_DEATH,
```

`MAXRESOURCES`（176）是法力水晶上限，`MAXRESOURCES_BLOOD` 起自动 +1 编号至 `MAXRESOURCES_DEATH`（2191）。枚举连续定义表明这组 tag 在设计上属于同一族。

---

以下代码展示客户端实际读取的符文相关 tag（均为 `COST_*`，非 `MAXRESOURCES_*`）：

### EntityBase.cs — `GetUnholyCost()` / `GetRuneCost()` / `HasRuneCost`（行：828-858）
```csharp
public int GetBloodCost()
{
    return this.GetTag(GAME_TAG.COST_BLOOD);
}

public int GetFrostCost()
{
    return this.GetTag(GAME_TAG.COST_FROST);
}

public int GetUnholyCost()
{
    return this.GetTag(GAME_TAG.COST_UNHOLY);
}

public RunePattern GetRuneCost()
{
    return new RunePattern(this.GetBloodCost(), this.GetFrostCost(), this.GetUnholyCost());
}

public bool HasRuneCost
{
    get
    {
        return this.GetBloodCost() + this.GetFrostCost() + this.GetUnholyCost() > 0;
    }
}
```

客户端通过 `GetUnholyCost()` 读取的是 `COST_UNHOLY`（2198），即卡牌上的符文消耗，而非 `MAXRESOURCES_UNHOLY`（2190，槽位上限）。`GetRuneCost()` 只传入血/冰/邪三种——无 Death；`EntityBase` 中无 `GetDeathCost()` 方法。

### RunePattern.cs — 构造函数 `RunePattern(EntityBase)`（行：94-104）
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

`RunePattern` 从实体读取三种 `COST_*` tag 构造符文模式，仅血/冰/邪——不含 Death。

### RunePattern.cs — `ValidRuneTypes` / `HasMaxAmountOfOneRuneType`（行：76-81, 246-252）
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

// ...

public static readonly RuneType[] ValidRuneTypes;  // 长度为 3（血/冰/邪），静态构造中初始化
```

`ValidRuneTypes` 仅含 3 种符文类型（血/冰/邪），不含 Death。`HasMaxAmountOfOneRuneType` 判断某一类符文是否达到总计上限 `MaxRuneSlots`——此上限约束的是三类符文之和（用于套牌构建），非单类 MAXRESOURCES 值。

### DeckRule_DeathKnightRuneLimit.cs — 类定义与 `MaxRuneSlots`（行：5-11, 77-78）
```csharp
public class DeckRule_DeathKnightRuneLimit : DeckRule
{
    public DeckRule_DeathKnightRuneLimit(DeckRulesetRuleDbfRecord record)
        : base(DeckRule.RuleType.DEATHKNIGHT_RUNE_LIMIT, record)
    {
        DeckRule_DeathKnightRuneLimit.MaxRuneSlots = record.MaxValue;
    }

    // ...

    public static int MaxRuneSlots = 3;
}
```

`MaxRuneSlots` 是静态字段，默认 3，被 dbf `DECK_RULESET_RULE` 记录的 `MaxValue` 字段覆盖。此字段约束套牌中三类符文之和（总计上限），与 MAXRESOURCES_UNHOLY（单类型上限）是不同维度的约束。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAXRESOURCES | 176 | 命名模式类比：法力水晶上限。与 RESOURCES (26) 配对使用的上限-当前值模式与此 tag 系列相同 |
| MAXRESOURCES_BLOOD | 2188 | 同族：血符文槽位上限 |
| MAXRESOURCES_FROST | 2189 | 同族：冰符文槽位上限 |
| MAXRESOURCES_DEATH | 2191 | 同族：Death 符文槽位上限（客户端 `RunePattern` 无此类型，客户端无消费代码） |
| RESOURCES_UNHOLY | 2194 | 配对：当前可用邪符文数（受此 tag 限制） |
| RESOURCES_BLOOD | 2192 | 配对：当前可用血符文数 |
| RESOURCES_FROST | 2193 | 配对：当前可用冰符文数 |
| RESOURCES_DEATH | 2195 | 配对：当前可用 Death 符文数（客户端无消费代码） |
| COST_UNHOLY | 2198 | 客户端读取：卡牌邪符文消耗（`EntityBase.GetUnholyCost()` 读取此 tag，非 MAXRESOURCES_UNHOLY） |
| COST_BLOOD | 2196 | 客户端读取：卡牌血符文消耗 |
| COST_FROST | 2197 | 客户端读取：卡牌冰符文消耗 |
| COST_DEATH | 2199 | 同族：枚举中存在，但客户端 `EntityBase` 无 `GetDeathCost()`、`RunePattern` 不含此类型、客户端零消费代码 |

## 值语义

**类型**：数值

具体值未在客户端代码中确认「未确认」。客户端的符文槽位约束由 `DeckRule_DeathKnightRuneLimit.MaxRuneSlots`（总计上限，默认 3）在套牌构建阶段强制执行——但这是三类符文之和的上限，并非 MAXRESOURCES_UNHOLY 的值。两者是不同维度的约束。
