# MAX_SIDEBOARD_CARDS (2931)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG 2) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

## 机制

MAX_SIDEBOARD_CARDS 定义一张副牌（Sideboard）来源卡牌允许携带的副牌卡牌数量上限。该 tag 存储在副牌来源卡牌的 EntityDef（卡牌定义）上，在创建副牌时被读取以限制副牌大小。

在 `SideboardDeck` 构造函数中，通过来源卡牌的 DBID 加载 EntityDef，从中读取 MAX_SIDEBOARD_CARDS 和 MIN_SIDEBOARD_CARDS 两个值——分别作为副牌的最大和最小卡牌数。`EntityBase.GetMaxSideboardCards()` 提供对 tag 值的直接读取封装，`HasSideboardCards()` 属性通过判断值是否大于 0 来确定该实体是否有副牌能力。

dbf 中有 2 条记录，值均为 3——意味着当前拥有此 tag 的卡牌允许最多 3 张副牌。值来自 dbf 卡牌静态配置。

### 值的来源

dbf 静态配置（CARD_TAG 表）。2 张卡牌预设为 3，含义为副牌卡牌数量上限。

### 生命周期

在创建副牌时从 EntityDef 读取一次（SideboardDeck 构造函数）。EntityBase 的 `GetMaxSideboardCards()` 可随时读取。对局中值不变化。

## 代码引用

### EntityBase.cs — `GetMaxSideboardCards()` / `HasSideboardCards`（行：864-875）

```csharp
// HasSideboardCards property (line 864-868)
get
{
	return this.GetMaxSideboardCards() > 0;
}

public int GetMaxSideboardCards()
{
	return this.GetTag(GAME_TAG.MAX_SIDEBOARD_CARDS);
}
```

**消费代码**：`GetMaxSideboardCards()` 封装 tag 读取。`HasSideboardCards` 属性判断值是否大于 0——作为"是否有副牌能力"的快捷检查。

### SideboardDeck.cs — 构造函数中读取副牌大小（行：73-81）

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

**消费代码**：SideboardDeck 构造时，通过来源卡牌的 DBID 加载 EntityDef，读取 MAX_SIDEBOARD_CARDS 和 MIN_SIDEBOARD_CARDS 确定副牌大小。`maxCards` 随后传给 `DeckSideboardDataModel` 用于 UI 展示和验证。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MIN_SIDEBOARD_CARDS | 3459 | 同 SideboardDeck 构造函数——与 MAX_SIDEBOARD_CARDS 配对定义副牌大小范围 |
| SIDEBOARD_TYPE | 3427 | 同 SideboardDeck 构造函数——定义副牌类型（TAG_SIDEBOARD_TYPE 枚举值） |

## 值语义

**类型**：整数

| 值 | 含义 |
|----|------|
| 0 | 无副牌能力 |
| 3 | 允许携带 3 张副牌（当前 dbf 中 2 张卡牌的值） |

## dbf

2 条记录，全部来自 CARD_TAG，值均为 3。表示当前有 2 张卡牌允许携带最多 3 张副牌。
