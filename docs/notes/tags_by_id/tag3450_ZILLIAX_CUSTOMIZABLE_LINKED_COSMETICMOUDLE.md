# ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE (3450)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag, HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` -> 8 records (CARD_TAG.json) | `_query_card_tag.py` -> 8 cards
> Blue circle 客户端可验证

## 机制

此 tag 用于 Zilliax 自定义系统中链接功能模块和外观模块。当一个功能模块（ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE = 3377）在 dbf 中配置了 ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE tag，其值指向一个外观模块的 dbf ID——当该功能模块被选中时，客户端用此链接的值来覆盖卡牌的视觉呈现。

客户端消费在两个位置：

1. **`CollectionDraggableCardVisual`**（行 594-597）：在拖拽卡牌时，如果实体有 LINKED_COSMETICMOUDLE tag，读取其值（dbf ID），加载对应外观模块的 EntityDef 来覆盖当前实体的视觉。这使得拖拽 display 显示的是"实际会是什么样"（链接的外观），而非功能模块本身的外观。

2. **`ZilliaxDeckSideboardTray.BuildSavedZilliaxVersions()`**（行 262）：在构建已保存的 Zilliax 版本时，将此 tag 清零（设为 0），因为已保存的完整卡牌不再需要模块间的链接关系。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——8 张卡牌带有此 tag。根据 `CollectionDraggableCardVisual` 中的用法（`GetTag(ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE)` 作为 EntityDef 的 ID），值应为 dbf ID（指向外观模块）。

### 生命周期

卡牌在 dbf 中静态配置。客户端在拖拽展示时读取。已保存版本中被清零。

## 代码引用

### CollectionDraggableCardVisual.cs — 拖拽视觉覆盖（行：594-601）

```csharp
if (entityDef != null && entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE))
{
    DefLoader defLoader = DefLoader.Get();
    this.m_inPlayEntityDefOverride = defLoader.GetEntityDef(entityDef.GetTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE), true);
    entityDef = this.m_inPlayEntityDefOverride;
    this.m_inPlayCardDefOverride = defLoader.GetCardDef(entityDef.GetCardId(), new CardPortraitQuality(1, this.m_premium));
    disposableCardDef = this.m_inPlayCardDefOverride;
}
```

读取 LINKED_COSMETICMOUDLE 的值作为 EntityDef ID，加载对应外观模块的 EntityDef 和 CardDef 来覆盖当前实体的视觉。`GetTag` 读取的是整数值（dbf ID），`GetEntityDef(..., true)` 用此 ID 加载实体定义。

### ZilliaxDeckSideboardTray.cs — `BuildSavedZilliaxVersions()`（行：260-264）

```csharp
map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE] = 0;
map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE] = 0;
map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE] = 0;
map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE] = 0;
map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION] = 1;
```

在构建已保存的完整 Zilliax 版本时，将 LINKED 系列 tag 与模块 tag 一起清零。已保存版本是完整的卡牌，不需要模块链接。

### GAME_TAG.cs — 枚举定义（行：2127）

```csharp
ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE = 3450,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE | 3377 | 此 tag 打在 functional 模块上，链接到 cosmetic 模块。GAME_TAG.cs 行 2125 |
| ZILLIAX_CUSTOMIZABLE_COSMETICMODULE | 3376 | 链接的目标——值指向 cosmetic 模块的 dbf ID。GAME_TAG.cs 行 2123 |
| ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE | 3470 | 对称的链接 tag——cosmetic 模块链接到 functional 模块。GAME_TAG.cs 行 2129 |
| ZILLIAX_CUSTOMIZABLE_SAVED_VERSION | 3477 | `BuildSavedZilliaxVersions()` 中与 LINKED tag 一起清零/设置的 tag。GAME_TAG.cs 行 2131 |

## 值语义

**类型**：数值（引用——值存储的是目标 cosmetic 模块的 dbf ID）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无链接——不覆盖视觉 |
| N（>0） | 指向 dbf ID = N 的外观模块——用此外观覆盖当前实体的视觉呈现 |

### dbf 记录

8 张卡牌在 CARD_TAG 中配置此 tag。这些卡牌推测均为 functional 模块，tag 值指向对应的 cosmetic 模块 dbf ID。
