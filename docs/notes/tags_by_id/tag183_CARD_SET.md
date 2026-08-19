# CARD_SET (183)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 3651 records (SUBSET_RULE.json) | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

CARD_SET 是一个枚举 tag，标识卡牌所属的扩展包/系列。值类型为 `TAG_CARD_SET` 枚举，在客户端通过以下方式消费：

1. **获取卡牌系列**：`EntityBase.GetCardSet()` 通过 `GetTag(GAME_TAG.CARD_SET)` 读取值并转换为 `TAG_CARD_SET` 枚举。若 tag 值为 INVALID，则回退到查询 Dbf 中的 CardSetTiming 记录来确定系列归属。
2. **显示系列名称**：Tags.cs 中将 CARD_SET 值转换为 `TAG_CARD_SET` 枚举的字符串形式用于 UI 展示（如卡牌收藏中显示"贫瘠之地的锤炼"等系列名）。
3. **占位卡牌创建**：GameDbfIndex.cs 在创建占位卡牌时硬编码 CARD_SET=7 作为 fallback 卡牌的默认系列。

注意：CARD_SET 在 CARD_TAG 中无记录（0 条），但 SUBSET_RULE 中有 3651 条规则引用——系列归属通过子集规则系统间接确定，而非直接写在卡牌的 CARD_TAG 中。

## 代码引用

### EntityBase.cs — GetCardSet() 系列查询（行 1276-1288）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/EntityBase.cs
public TAG_CARD_SET GetCardSet()
{
    TAG_CARD_SET tag = (TAG_CARD_SET)this.GetTag(GAME_TAG.CARD_SET);  // line 1278
    if (tag != TAG_CARD_SET.INVALID)
    {
        return tag;
    }
    CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(this.m_cardIdInternal);
    if (cardRecord != null)
    {
        List<CardSetTimingDbfRecord> cardSetTimingsForCard =
            GameUtils.GetCardSetTimingsForCard(cardRecord.ID);
        // ... fallback to CardSetTiming Dbf query ...
    }
}
```

**消费模式**：`GetTag(GAME_TAG.CARD_SET)` → 强制转换为 `TAG_CARD_SET` 枚举。有 fallback 机制：若 tag 值为 INVALID，则从 Dbf CardSetTiming 表推断系列。

### GameDbfIndex.cs — 占位卡牌创建（行 1023-1024）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/GameDbfIndex.cs
Dictionary<GAME_TAG, int> dictionary = new Dictionary<GAME_TAG, int>();
dictionary.Add(GAME_TAG.CARD_SET, 7);    // line 1024 — hardcoded CARD_SET=7 for placeholder
dictionary.Add(GAME_TAG.CARDTYPE, 4);
dictionary.Add(GAME_TAG.CLASS, 4);
```

**消费模式**：创建占位卡牌（Placeholder Card）时硬编码 CARD_SET=7（`TAG_CARD_SET` 枚举中对应 NONE）。这是客户端本地创建，非服务端下发。

### Tags.cs — tag 值转字符串显示（行 38, 196-197）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/Tags.cs
if (game_TAG == GAME_TAG.CARD_SET)       // line 38
{
    goto IL_1C3;
}
// ...
IL_1C3:
    try
    {
        TAG_CARD_SET tag_CARD_SET = (TAG_CARD_SET)val;   // line 196
        arg2 = tag_CARD_SET.ToString();                   // line 197
    }
    catch (Exception)
    { /* fallback */ }
```

**消费模式**：将 CARD_SET 的数值转换为 `TAG_CARD_SET` 枚举的字符串名（如 "TROLL"，"GILNEAS" 等），用于游戏 UI 中显示系列名称。

### GAME_TAG.cs — 枚举定义

```csharp
CARD_SET = 183,
```

## 值语义

| 维度 | 说明 |
|------|------|
| 类型 | 枚举 (`TAG_CARD_SET`) |
| 值域 | `TAG_CARD_SET` 枚举成员，部分示例：INVALID=0, BASIC=2, EXPERT1=3, NONE=7, TGT=14, GANGS=21, UNGORO=23, ICECROWN=1001, GILNEAS=1125, TROLL=1129, DALARAN=1130, DRAGONS=1347, BATTLEGROUNDS=1453, THE_BARRENS=1525, STORMWIND=1578, CORE=1637, ...（完整枚举见 `TAG_CARD_SET.cs`） |
| 证据 | EntityBase.cs 强制转换为 `(TAG_CARD_SET)`；Tags.cs 调用 `.ToString()` 获取枚举名；GameDbfIndex.cs 使用整数 7 |
| 写入方 | 服务端通过 SUBSET_RULE 系统确定——3651 条 SUBSET_RULE 记录以 CARD_SET 为 tagId |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| SUBSET_RULE | 3651 | 系列归属通过子集规则系统确定。每条规则含 subsetId、CARD_SET tagId、m_minValue/m_maxValue（= TAG_CARD_SET 枚举值）。无 CARD_TAG 记录 |

CARD_SET 不在 CARD_TAG 中，而是通过 SUBSET_RULE.json 中的子集规则将卡牌映射到系列。3651 条规则覆盖了所有已发布卡牌的系列归属。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDTYPE | 202 | GameDbfIndex.cs 占位卡牌创建中同组硬编码的 tag，分别定义占位卡牌的系列、类型、职业等 |
| CLASS | 199 | 同上，占位卡牌创建中的同组 tag |
| RARITY | 203 | 同上，占位卡牌创建中的同组 tag |
| FACTION | 201 | 同上，占位卡牌创建中的同组 tag |
