# MIN_SIDEBOARD_CARDS (3459)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag, HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` -> 1 records (CARD_TAG.json) | `_query_card_tag.py` -> 1 cards
> Blue circle 客户端可验证

## 机制

此 tag 定义一张卡牌（OwnerCard）的备牌栏（Sideboard）最小卡牌数量。与 `SIDEBOARD_TYPE`（3427）和 `MAX_SIDEBOARD_CARDS` 配对使用——SIDEBOARD_TYPE 决定备牌类型（ETC/Zilliax），MAX_SIDEBOARD_CARDS 和 MIN_SIDEBOARD_CARDS 决定容量范围。

客户端消费在两个位置：

1. **`CollectionDeck.GetMissingSideboardCardCount()`**（行 660-667）：遍历所有 sideboard，读取 OwnerCard 的 MIN_SIDEBOARD_CARDS 值。如果 sideboard 中卡牌总数 < 最小值，计为缺失——用于验证备牌栏是否已达到最低卡牌要求。

2. **`SideboardDeck` 构造函数**（行 79）：初始化 sideboard 时读取 MIN_SIDEBOARD_CARDS 存入 data model（与 MAX_SIDEBOARD_CARDS 同时读取）。用于后续 UI 逻辑。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——1 张卡牌带有此 tag。这张卡牌推测是 Zilliax 或 ETC（备牌栏拥有者卡牌）。

### 生命周期

卡牌在 dbf 中静态配置。客户端在备牌栏初始化和套牌完整性检查时读取。

## 代码引用

### CollectionDeck.cs — `GetMissingSideboardCardCount()`（行：654-667）

```csharp
public int GetMissingSideboardCardCount()
{
    int num = 0;
    foreach (KeyValuePair<string, SideboardDeck> keyValuePair in this.GetAllSideboards())
    {
        EntityDef entityDef = DefLoader.Get().GetEntityDef(keyValuePair.Key);
        if (entityDef.HasTag(GAME_TAG.MIN_SIDEBOARD_CARDS))
        {
            int tag = entityDef.GetTag(GAME_TAG.MIN_SIDEBOARD_CARDS);
            int totalCardCount = keyValuePair.Value.GetTotalCardCount();
            if (totalCardCount < tag)
            {
                num += tag - totalCardCount;
            }
```

检查每个 sideboard 是否达到最低卡牌要求。读取 MIN_SIDEBOARD_CARDS 值，与当前 sideboard 卡牌总数比较。不足时累加缺失数量（用于"套牌不完整"警告等 UI 提示）。

### SideboardDeck.cs — 构造函数（行：73-81）

```csharp
int maxCards = 0;
int minCards = 0;
EntityDef entityDef = DefLoader.Get().GetEntityDef(this.OwnerCardDbId, true);
if (entityDef != null)
{
    maxCards = entityDef.GetTag(GAME_TAG.MAX_SIDEBOARD_CARDS);
    minCards = entityDef.GetTag(GAME_TAG.MIN_SIDEBOARD_CARDS);
}
this.SideboardType = entityDef.GetTag<TAG_SIDEBOARD_TYPE>(GAME_TAG.SIDEBOARD_TYPE);
```

SideboardDeck 基类构造函数。从 OwnerCard 实体读取 MIN_SIDEBOARD_CARDS 和 MAX_SIDEBOARD_CARDS，存入 data model 用于后续逻辑（如"保存"按钮是否可点击、sideboard 完整性验证等）。

### GAME_TAG.cs — 枚举定义（行：1669）

```csharp
MIN_SIDEBOARD_CARDS = 3459,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAX_SIDEBOARD_CARDS | 2931 | 同一构造函数中读取——备牌栏最大卡牌数。与 MIN 配对定义容量范围 |
| SIDEBOARD_TYPE | 3427 | 同一构造函数中读取——决定备牌类型（ETC/Zilliax） |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无最低要求（不检查最小值） |
| N（>0） | 备牌栏至少需要 N 张卡牌。若实际卡牌数 < N，视为不完整 |

### dbf 记录

1 张卡牌在 CARD_TAG 中配置此 tag。推测为 ETC 或 Zilliax 卡牌（备牌栏拥有者）。
