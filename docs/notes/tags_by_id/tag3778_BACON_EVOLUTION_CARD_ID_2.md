# BACON_EVOLUTION_CARD_ID_2 (3778)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards

## 机制

BACON_EVOLUTION_CARD_ID_2 存储酒馆战棋（Battlegrounds）中一张卡牌的第二进化目标卡牌 ID。与 `BACON_EVOLUTION_CARD_ID` 配对——前者存储第一进化目标，此 tag 存储第二进化目标。值是一个整数（卡牌 database ID），用于在鼠标悬停时通过 `SetupEvolutionCards()` 渲染进化预览。

### 值的来源

dbf 静态配置。2 张卡牌在 `CARD_TAG.json` 中有此 tag，值分别为 109744 和 113130（对应进化目标卡牌的 database ID）。

## 代码引用

### Card.cs — 鼠标悬停展示进化卡牌（行：502-504）

```csharp
if (!(this.m_zone is ZoneSecret) && !this.IsAllowedToShowTooltip() && this.m_entity != null
    && this.SetupEvolutionCards(ref this.m_evolutionCardActor, GAME_TAG.BACON_EVOLUTION_CARD_ID,
        global::Card.EVOLUTION_CARD_OFFSET_LEFT, global::Card.EVOLUTION_CARD_OFFSET_RIGHT))
{
    this.SetupEvolutionCards(ref this.m_evolutionCardActor2, GAME_TAG.BACON_EVOLUTION_CARD_ID_2,
        global::Card.EVOLUTION_CARD_OFFSET_LEFT_2, global::Card.EVOLUTION_CARD_OFFSET_RIGHT_2);
}
```

在鼠标悬停到酒馆战棋卡牌时，先读取 `BACON_EVOLUTION_CARD_ID` 渲染第一进化预览。如果成功，再读取 `BACON_EVOLUTION_CARD_ID_2` 渲染第二进化预览（使用独立的 actor 和偏移量 `EVOLUTION_CARD_OFFSET_LEFT_2`）。

### GAME_TAG.cs — 枚举定义

```csharp
BACON_EVOLUTION_CARD_ID_2 = 3778,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_EVOLUTION_CARD_ID | - | 配对 tag。第一进化目标卡牌 ID，在 `SetupEvolutionCards()` 同一代码块中先于 ID_2 被读取 |

## 值语义

**类型**：数值（卡牌 database ID，引用）

| 值 | 含义 |
|----|------|
| 0 | 无第二进化目标 |
| >0 | 进化目标卡牌的 database ID（从 dbf 数据特征推断——记录值 109744/113130 为大整数，符合卡牌 ID 特征） |

**dbf**：CARD_TAG.json 2 条记录。值 109744 和 113130，各对应 1 张卡牌。
