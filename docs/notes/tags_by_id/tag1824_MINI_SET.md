# MINI_SET (1824)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 806 records (CARD_TAG.json 786 + SUBSET_RULE.json 20) | `_query_card_tag.py` → 786 cards

## 机制

标记一张卡牌属于某个迷你系列（Mini-Set）。在卡牌收藏管理界面中，拥有此 tag 的卡牌会被添加迷你系列名称作为可搜索关键词，使玩家可以通过迷你系列名称搜索到这些卡牌。

客户端只在 CollectibleCard 的可搜索关键词构建阶段读取此 tag——将所有拥有 MINI_SET tag 的卡牌的所属扩展包名称的迷你系列版本加入搜索索引。index 中仅记录了一个客户端引用点（CollectibleCard.cs 收藏搜索），推测此 tag 不参与对局逻辑，纯为 UI 搜索功能服务。

### 值的来源

服务端通过 dbf 静态配置下发。CARD_TAG 中有 786 条记录，全部值为 1（布尔标记）。此外 SUBSET_RULE dbf 表中有 20 条相关记录，用于定义迷你系列卡牌与主扩展包的从属关系（如某张卡牌属于某个迷你系列，该迷你系列又是某个主扩展包的子集）。

### 生命周期

收藏界面加载卡牌时由客户端读取。对局中不使用——客户端代码仅在收藏管理的可搜索关键词构建中引用此 tag。

## 代码引用

### CollectibleCard.cs — 可搜索关键词构建（行：421-424）

```csharp
if (this.m_EntityDef.HasTag(GAME_TAG.MINI_SET))
{
    CollectibleCardFilter.AddSearchableTokensToSet<TAG_CARD_SET>(this.Set, new Func<TAG_CARD_SET, bool>(GameStrings.HasMiniSetName), new Func<TAG_CARD_SET, string>(GameStrings.GetMiniSetName), this.m_SearchableTokens);
}
```

当卡牌实体定义中有 `MINI_SET` tag 时，将该卡牌的扩展包集合（`TAG_CARD_SET`）的迷你系列名称加入可搜索关键词集合。这样玩家在收藏中搜索迷你系列名称时能匹配到对应的卡牌。

### GameDbf.cs — dbf 表加载（行：519）

```csharp
GameDbf.MiniSet = Dbf<MiniSetDbfRecord>.Load("MINI_SET", format);
```

客户端加载 `MINI_SET` dbf 表，该表包含迷你系列的定义信息（包括名称等）。

### GAME_TAG.cs — 枚举定义（行：2773-2774 附近）

```csharp
MINI_SET = 1824,
```

## 关联 tag

无直接代码关联的 tag。此 tag 在客户端中仅用于搜索关键词构建，不与其他 tag 交互。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 普通卡牌——不属于迷你系列 |
| 1 | 迷你系列卡牌——收藏搜索中可按迷你系列名称检索 |

### dbf 记录摘要

- **CARD_TAG.json**：786 条记录，全部值为 1
- **SUBSET_RULE.json**：20 条记录，定义迷你系列与主扩展包的子集关系
- 记录分布：覆盖多个扩展包的迷你系列卡牌
