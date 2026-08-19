# FACTION (201)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 2 files, 2 call sites
> `_query_dbf_tag.py` → 6185 records (CARD_TAG.json) | `_query_card_tag.py` → 6185 cards

## 机制

FACTION 是一个枚举 tag，标记卡牌的阵营归属（部落/联盟/中立）。这是每个随从卡牌的基础属性之一，与 CARDSET、CARDTYPE、CLASS、RARITY 并列为核心分类 tag。来自经典魔兽世界设定，与佣兵模式中的 `LETTUCE_FACTION`（tag 2720）是完全不同的系统。

客户端消费场景为 enum_only 引用：
1. `GameDbfIndex.cs` — 生成占位卡牌时，FACTION=3 (NEUTRAL) 作为占位卡基础属性之一
2. `Tags.cs` — DebugTagValue 中将 FACTION 作为特殊枚举格式化分支（类似 CLASS、CARDRACE、RARITY），显示枚举名而非原始数字

客户端没有 HasTag/GetTag/SetTag 调用——阵营归属的实际游戏逻辑（如阵营 buff、阵营限制等）完全由服务端处理。

注意：`Actor.cs` 中的 `GetHearthstoneFaction()` 方法和 `VALID_FACTIONS` 列表使用的是 MSoG 帮派标签（`GRIMY_GOONS`、`KABAL`、`JADE_LOTUS`）和星际迷你包阵营（`ZERG`、`TERRAN`、`PROTOSS`），均与 FACTION (201) 无关。

### 值的来源

dbf 静态数据：CARD_TAG 中有 6185 条记录。值分布：1=HORDE, 2=ALLIANCE, 3=NEUTRAL，绝大部分为 NEUTRAL。全为非引用 tag（isReferenceTag=0），即直接数值赋值。

### 生命周期

- **写入**：卡牌创建时从 dbf 静态加载
- **读取**：GameDbfIndex 占位卡生成时硬编码为 NEUTRAL；Tags.cs debug 输出
- **变化**：对局中保持不变（阵营是卡牌固有属性）
- **持久性**：卡牌生命周期内不变

## 代码引用

### GameDbfIndex.cs — 占位卡牌生成（行：1023-1032）

```csharp
Dictionary<GAME_TAG, int> dictionary = new Dictionary<GAME_TAG, int>();
dictionary.Add(GAME_TAG.CARD_SET, 7);
dictionary.Add(GAME_TAG.CARDTYPE, 4);
dictionary.Add(GAME_TAG.CLASS, 4);
dictionary.Add(GAME_TAG.RARITY, 4);
dictionary.Add(GAME_TAG.FACTION, 3);
dictionary.Add(GAME_TAG.COST, 9);
dictionary.Add(GAME_TAG.HEALTH, 8);
dictionary.Add(GAME_TAG.ATK, 6);
```

生成占位卡（Placeholder Card）时，FACTION 被设为 3（NEUTRAL）——与其他基础属性（CARD_SET=7, CARDTYPE=4, CLASS=4, RARITY=4）一同初始化。

### Tags.cs — `DebugTag()` 调试显示（行：50-51, 149-159）

```csharp
case GAME_TAG.FACTION:
    goto IL_167;
// ...
IL_167:
try
{
    TAG_FACTION tag_FACTION = (TAG_FACTION)val;
    arg2 = tag_FACTION.ToString();
    goto IL_1DA;
}
catch (Exception)
{
    goto IL_1DA;
}
```

将 tag 值直接 cast 为 `TAG_FACTION` 枚举并取 `ToString()`，用于调试/日志输出中的 tag 名称显示。

### TAG_FACTION.cs — 值枚举（行：5-13）

```csharp
public enum TAG_FACTION
{
    INVALID,
    HORDE,
    ALLIANCE,
    NEUTRAL
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_FACTION | 2720 | 佣兵模式阵营系统——独立的基础分类，与 FACTION (201) 是不同的系统 |
| CLASS | 199 | 同为卡牌核心分类 tag；GameDbfIndex 中与 FACTION 同在一个 Dictionary 初始化块中 |
| CARDRACE | 200 | Tags.cs 中与 FACTION 相邻的枚举格式化 tag |
| KABAL | 484 | 加基森帮派 tag 之一（Actor.cs 的 VALID_FACTIONS 使用，与 FACTION 无关但易混淆） |

## 值语义

**类型**：枚举（TAG_FACTION）

| 值 | 枚举名 | 含义 |
|----|--------|------|
| 0 | INVALID | 无阵营 |
| 1 | HORDE | 部落 |
| 2 | ALLIANCE | 联盟 |
| 3 | NEUTRAL | 中立（绝大多数卡牌为此值） |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 6185 | 值 1/2/3；isReferenceTag 均为 0（直接数值） |
