# LETTUCE_ALLIANCE (2279)

## 机制

佣兵模式（Lettuce）中标识一个佣兵属于"联盟"阵营的布尔 tag。

客户端代码并不直接读取此 tag。阵营判定实际走的是另一个 tag `LETTUCE_FACTION`（ID 2720，枚举型 `TAG_LETTUCE_FACTION`，其中 `ALLIANCE = 1`）。两者语义意图相同（标记联盟归属），但实现方式不同：`LETTUCE_ALLIANCE` 是按阵营名拆分的独立布尔 tag，`LETTUCE_FACTION` 是统一的枚举 tag——客户端只看后者。

### 值的来源

未确认。CARD_TAG 无记录（0 条），dbf 中无卡牌携带此 tag。无客户端代码消费此 tag。

### 生命周期

未确认。客户端代码中没有对此 tag 的读取、写入或修改逻辑。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：855）

```csharp
LETTUCE_ALLIANCE = 2279,
```

仅声明 tag ID 常量。Assembly-CSharp 的 4093 个 .cs 文件中未找到任何 `HasTag` / `GetTag` / `SetTag` 调用引用 `LETTUCE_ALLIANCE` 或 tag ID `2279`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_FACTION | 2720 | 语义意图相同（标记联盟归属），实现方式不同。`LETTUCE_FACTION` 是枚举型 tag，客户端实际用它读取阵营（`TAG_LETTUCE_FACTION.ALLIANCE = 1` 等价于 `LETTUCE_ALLIANCE = 1`）。`LETTUCE_ALLIANCE` 是按阵营拆分的独立布尔 tag，客户端无消费代码 |

### LETTUCE_FACTION 的客户端消费代码

以下代码片段展示客户端如何通过 `LETTUCE_FACTION` 读取阵营——而非通过 `LETTUCE_ALLIANCE`。

**Actor.cs — `UpdateFactionBanner()`（行：3058-3059）**

```csharp
TAG_LETTUCE_FACTION tag = entityDef.GetTag<TAG_LETTUCE_FACTION>(GAME_TAG.LETTUCE_FACTION);
bool flag2 = tag > TAG_LETTUCE_FACTION.NONE;
```

通过 `GetTag<TAG_LETTUCE_FACTION>(GAME_TAG.LETTUCE_FACTION)` 读取阵营枚举值，用于控制佣兵头像的阵营旗帜显示。

**CollectibleCard.cs — `MercenaryFaction` 属性（行：197-202）**

```csharp
public TAG_LETTUCE_FACTION MercenaryFaction
{
    get
    {
        return this.m_EntityDef.GetTag<TAG_LETTUCE_FACTION>(GAME_TAG.LETTUCE_FACTION);
    }
}
```

收藏界面读取佣兵阵营，用于搜索过滤。

**GameStrings.cs — `s_mercenaryFactionNames`（行：2561-2590）**

```csharp
public static Map<TAG_LETTUCE_FACTION, string> s_mercenaryFactionNames = new Map<TAG_LETTUCE_FACTION, string>
{
    { TAG_LETTUCE_FACTION.ALLIANCE, "GLOBAL_MERCENARY_FACTION_ALLIANCE" },
    { TAG_LETTUCE_FACTION.HORDE,   "GLOBAL_MERCENARY_FACTION_HORDE" },
    { TAG_LETTUCE_FACTION.EMPIRE,  "GLOBAL_MERCENARY_FACTION_EMPIRE" },
    { TAG_LETTUCE_FACTION.EXPLORER, "GLOBAL_MERCENARY_FACTION_EXPLORER" },
    { TAG_LETTUCE_FACTION.LEGION,  "GLOBAL_MERCENARY_FACTION_LEGION" },
    { TAG_LETTUCE_FACTION.PIRATE,  "GLOBAL_MERCENARY_FACTION_PIRATE" },
    { TAG_LETTUCE_FACTION.SCOURGE, "GLOBAL_MERCENARY_FACTION_SCOURGE" },
};
```

阵营枚举值到本地化 key 的映射表。`HasMercenaryFactionName()` / `GetMercenaryFactionName()` 方法基于此表工作。

## 值语义

**类型**：布尔

在 GameTag 系统中，tag 不存在于实体上时默认值为 0，因此"未设置"与"=0"等价。

| 值 | 含义 |
|----|------|
| 0 | 非联盟阵营（或 tag 未设置） |
| 1 | 联盟阵营（佣兵属于 Alliance 派系） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 此 tag 是否被服务端使用 | 客户端 C# 无消费代码 | CARD_TAG 无记录，客户端无引用；可能是服务端运行时设置的派生 tag |
| 2 | 值何时被写入 | 客户端代码无 SetTag 调用 | dbf 中无卡牌预设，无客户端写入逻辑 |
| 3 | `LETTUCE_ALLIANCE` (2279) 与 `LETTUCE_FACTION` (2720) 的确切关系 | 客户端只消费后者，不使用前者 | `LETTUCE_FACTION` 的客户端实现完整（Actor.cs / CollectibleCard.cs / GameStrings.cs）；`LETTUCE_ALLIANCE` 可能是早期设计遗留的分解布尔 tag，后来被枚举型的 `LETTUCE_FACTION` 取代，也可能服务端仍在写入两者 |
