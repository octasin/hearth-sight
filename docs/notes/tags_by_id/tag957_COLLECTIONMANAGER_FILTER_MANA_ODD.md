# COLLECTIONMANAGER_FILTER_MANA_ODD (957)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG 2) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证 — GetTag 存在

## 机制

COLLECTIONMANAGER_FILTER_MANA_ODD 是卡牌收藏管理器的过滤标记 tag，与 `COLLECTIONMANAGER_FILTER_MANA_EVEN (956)` 成对。在 EntityBase 中通过 `GetTag` 读取，提供 `IsCollectionManagerFilterManaCostByOdd` 属性——用于判断卡牌是否应被"奇数法力消耗"过滤器匹配。

两者推测用于炉石的"套牌构筑限制"系统——奇数套牌（推测对应噬月者巴库等效果）只能包含法力消耗为奇数的卡牌，而此 tag 标记某些卡牌应被奇数过滤器视为匹配。调用方（谁使用了 IsCollectionManagerFilterManaCostByOdd 属性）未在代码截取的上下文中出现，推测在卡牌收藏 UI 的筛选或套牌验证逻辑中。

### 值的来源

dbf 静态配置写入。CARD_TAG 中 2 条记录均 value=1（cardId 48158 和 111687）。

### 生命周期

客户端通过 GetTag 属性查询读取。写入方未在客户端代码中，推测由服务端从 dbf 配置加载。对局中值推测不会变化。

## 代码引用

### EntityBase.cs — `IsCollectionManagerFilterManaCostByOdd` 属性（行：1324-1330）

```csharp
// Token: 0x17002FE8 RID: 12264
// (get) Token: 0x060130DB RID: 78043 RVA: 0x0011B6A5 File Offset: 0x001198A5
public bool IsCollectionManagerFilterManaCostByOdd
{
    get
    {
        return this.GetTag(GAME_TAG.COLLECTIONMANAGER_FILTER_MANA_ODD) != 0;
    }
}
```

布尔属性——当 COLLECTIONMANAGER_FILTER_MANA_ODD 值为非零时返回 true。与 `IsCollectionManagerFilterManaCostByEven`（偶数版本，tag956）代码结构完全对称。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COLLECTIONMANAGER_FILTER_MANA_EVEN | 956 | GAME_TAG.cs 中相邻枚举，命名对称，代码结构完全一致（EntityBase 有对应的 Even/Odd 属性对） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 卡牌被奇数法力消耗过滤器匹配（CARD_TAG 中 2 条记录均为 1） |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | cardId 48158 和 111687，均 value=1, isReferenceTag=0 |
