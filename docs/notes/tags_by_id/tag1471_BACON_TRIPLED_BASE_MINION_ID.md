# BACON_TRIPLED_BASE_MINION_ID (1471)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 3 call sites
> `_query_dbf_tag.py` → 1125 records (CARD_TAG) | `_query_card_tag.py` → 1125 cards
> 🔵 客户端可验证

## 机制

此 tag 记录酒馆战棋中三连随从的原始基础随从 ID。推测当玩家凑齐三个相同随从获得三连金卡时，游戏将合成前的原始随从 ID 存入该 tag，供卡牌文本构建器在生成卡牌描述时引用。

客户端在 `BattlegroundsZilliaxCardTextBuilder`（酒馆战棋 Zilliax 模块化随从的专用文本构建器）中消费此 tag。`BuildCardTextInternal()` 从实体和 EntityDef 两个路径读取该 tag 的值（同时读取 `BACON_TRIPLED_BASE_MINION_ID2` 和 `BACON_TRIPLED_BASE_MINION_ID3`），用于填充卡牌描述文本中的占位符（如"战吼：发现一个 {0}、{1} 或 {2}"）。

读取有双路径回退逻辑：`GetTripleBaseMinionID()` 方法先从实体运行时值读取，若为 0（未设置）则回退到 EntityDef 静态定义。`OnTagChange()` 监听 tag 变化——当 tag 值更新时触发 `UpdateTextComponents()` 刷新卡牌文本。tag 变化的检测范围涵盖了三个相邻枚举值（`BACON_TRIPLED_BASE_MINION_ID`、`BACON_TRIPLED_BASE_MINION_ID2`、`BACON_TRIPLED_BASE_MINION_ID3`），利用枚举连续定义（ID2=3499, ID3=3500，差值 1）做高效判断。

写入方未在客户端代码中暴露，推测由服务端在三连合成时设置。该 tag 在 dbf 中有 1125 条 CARD_TAG 记录，说明大量酒馆战棋随从预配置了此字段（dbf 中的静态默认值，运行时可能被服务端覆盖）。

## 代码引用

### BattlegroundsZilliaxCardTextBuilder.cs — `GetTripleBaseMinionID()`（行：42-50）

```csharp
private int GetTripleBaseMinionID(Entity entity, GAME_TAG tag)
{
    int tag2 = entity.GetTag(tag);
    if (tag2 == 0)
    {
        tag2 = entity.GetEntityDef().GetTag(tag);
    }
    return tag2;
}
```

读取逻辑：优先从实体运行时值取，若为 0 则回退到 EntityDef（卡牌静态定义）中的值。这意味着即使服务端未设置运行时的三连 ID，卡牌文本仍可显示 dbf 中的预配置值。

### BattlegroundsZilliaxCardTextBuilder.cs — `BuildCardTextInternal(Entity)`（行：53-62）

```csharp
protected string BuildCardTextInternal(Entity entity)
{
    string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
    return this.BuildCardText(rawCardTextInHand, new int[]
    {
        this.GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID),
        this.GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID2),
        this.GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID3)
    });
}
```

从 `Entity` 对象读取三个三连基础随从 ID，传入卡牌文本构建流程。

### BattlegroundsZilliaxCardTextBuilder.cs — `BuildCardTextInternal(EntityDef)`（行：65-74）

```csharp
protected string BuildCardTextInternal(EntityDef entityDef)
{
    string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
    return this.BuildCardText(rawCardTextInHand, new int[]
    {
        entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID),
        entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID2),
        entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID3)
    });
}
```

从 `EntityDef` 对象直接读取 tag——`EntityDef` 是卡牌的静态定义，此路径用于手牌中尚未实例化为实体的卡牌。

### BattlegroundsZilliaxCardTextBuilder.cs — `OnTagChange()`（行：95-107）

```csharp
public override void OnTagChange(Card card, TagDelta tagChange)
{
    GAME_TAG tag = (GAME_TAG)tagChange.tag;
    if (tag == GAME_TAG.BACON_TRIPLED_BASE_MINION_ID || tag - GAME_TAG.BACON_TRIPLED_BASE_MINION_ID2 <= 1)
    {
        if (card != null && card.GetActor() != null)
        {
            card.GetActor().UpdateTextComponents();
            return;
        }
    }
    else
    {
```

监听 tag 变化：当 `BACON_TRIPLED_BASE_MINION_ID`（1471）或 `BACON_TRIPLED_BASE_MINION_ID2`（3499）/ `BACON_TRIPLED_BASE_MINION_ID3`（3500）更新时刷新卡牌文本。后半条件利用枚举值连续（3499 和 3500 相邻，差值 1）来覆盖后两个 tag——`tag - 3499 <= 1` 即覆盖 3499 和 3500。

### GAME_TAG.cs — 枚举定义（行：1691-1695）

```csharp
BACON_TRIPLED_BASE_MINION_ID = 1471,
BACON_TRIPLED_BASE_MINION_ID2 = 3499,
BACON_TRIPLED_BASE_MINION_ID3,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRIPLED_BASE_MINION_ID2 | 3499 | 同一代码块中读取，记录第二个三连基础随从 ID |
| BACON_TRIPLED_BASE_MINION_ID3 | 3500 | 同一代码块中读取，记录第三个三连基础随从 ID |
| BACON_TRIPLE_UPGRADE_MINION_ID | 1429 | 同属三连机制的 tag，在 GAME_TAG.cs 中相邻定义 |

## 值语义

**类型**：数值（引用——存储其他实体的 card ID）

| 值 | 含义 |
|----|------|
| 0 | 未设置——`GetTripleBaseMinionID()` 此时回退读取 EntityDef 静态值 |
| N（>0） | 合成前的原始基础随从 card ID |

**dbf**：1125 条 CARD_TAG 记录，分布在大量酒馆战棋随从卡牌中。tag 值指向另一个 card ID（引用类型），为 dbf 预配置值；运行时服务端可能在三连合成时覆盖为实际合成的基础随从 ID。
