> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 10 records (CARD_TAG 9 + SUBSET_RULE 1) | `_query_card_tag.py` → 9 cards
> 🔵 客户端可验证

# GAME_MODE_BUTTON_SLOT (1438)

## 机制

GAME_MODE_BUTTON_SLOT 是一个枚举型 tag，指定一张 GAME_MODE_BUTTON 类型的卡牌应该放置在哪个 UI 槽位。

客户端代码中，`ZoneGameModeButton.CanAcceptTags()` 方法将此 tag 的值与区域的 `m_ButtonSlot` 字段进行比较——只有当卡牌的 GAME_MODE_BUTTON_SLOT 等于区域的槽位编号时，该卡牌才能被放入该区域。这实现了多槽位游戏模式按钮的分槽放置。

从名称和值分布推断，此 tag 用于将不同的游戏模式按钮（如标准模式、狂野模式、竞技场、酒馆战棋等）分配到不同的 UI 槽位。

### 值的来源

值来自 dbf 静态数据（CARD_TAG.json，9 条记录）。SUBSET_RULE 中有一条规则（m_ruleType=1, m_minValue=3, m_maxValue=3），用于筛选槽位 3 的卡牌。

### 生命周期

在对局/模式选择界面初始化时从 dbf 加载，对局期间不变。客户端仅读取（GetTag），不写入。

## 代码引用

### ZoneGameModeButton.cs — `CanAcceptTags()`（行：15）
```csharp
public override bool CanAcceptTags(int controllerId, TAG_ZONE zoneTag, TAG_CARDTYPE cardType, Entity entity)
{
    return base.CanAcceptTags(controllerId, zoneTag, cardType, entity) && cardType == TAG_CARDTYPE.GAME_MODE_BUTTON && entity != null && entity.GetTag(GAME_TAG.GAME_MODE_BUTTON_SLOT) == this.m_ButtonSlot;
}
```
ZoneGameModeButton 是游戏模式按钮的放置区域。`CanAcceptTags` 方法在基础条件（控制器 ID、区域 tag、卡牌类型）之外，额外检查卡牌的 GAME_MODE_BUTTON_SLOT 是否匹配区域的 `m_ButtonSlot`。只有槽位匹配的按钮卡牌才能被接受。

## 关联 tag

无明确关联 tag。此 tag 在客户端代码中独立使用，仅与 ZoneGameModeButton 的区域逻辑相关。

## 值语义

**类型**：枚举

| 值 | 含义 |
|----|------|
| 1 | 第一槽位（dbf 中 1 张卡牌使用） |
| 2 | 第二槽位（dbf 中 2 张卡牌使用） |
| 3 | 第三槽位（dbf 中 6 张卡牌使用，SUBSET_RULE 筛选标准） |

值分布来自 `_query_card_tag.py` 的数据。
