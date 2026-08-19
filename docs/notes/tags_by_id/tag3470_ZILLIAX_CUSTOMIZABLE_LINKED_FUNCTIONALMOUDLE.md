# ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE (3470)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` -> 8 records (CARD_TAG.json) | `_query_card_tag.py` -> 8 cards
> Blue circle 客户端可验证

## 机制

此 tag 存储 Zilliax 自定义系统中与功能模块（functional module）链接的外观模块（cosmetic module）的卡牌 DB ID。Zilliax Deluxe 3000 系统允许玩家选择功能模块和外观模块组合成自定义卡牌。功能模块定义卡牌的游戏效果（如 Rush、Lifesteal），但每个功能模块也自带一个默认的外观。当玩家为功能模块选择了不同的外观时，`ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE` 记录"这个功能模块当前关联了哪个外观模块"。

客户端消费在两个位置：

1. **`ZilliaxDeckSideboardTray`**（行 263）：在构建自定义 Zilliax 预览实体时，将此 tag 重置为 0——预览模式下不需要链接关系。

2. **`ZilliaxPortraitCardVisual`**（行 26）：在显示 Zilliax 肖像美术时，从外观模块的 EntityDef 中读取此 tag 的值作为卡牌 DB ID，然后用 `TranslateDbIdToCardId()` 转换获取卡牌 ID，用于创建可拖拽的外观模块 tile。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——8 张卡牌带有此 tag。这些是功能模块与外观模块的绑定记录，定义了哪个功能模块默认关联哪个外观。写入方推测在 dbf 中静态配置，客户端仅读取。

### 生命周期

卡牌在 dbf 中静态配置。客户端在 Zilliax 自定义界面（Portrait 显示、预览构建）时读取。

## 代码引用

### ZilliaxDeckSideboardTray.cs — 预览构建（行：263）

```csharp
map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE] = 0;
```

在构建自定义 Zilliax 的预览时，将链接功能模块 tag 重置为 0。预览模式下不需要模块之间的链接关系——预览实体展示的是组合结果而非模块关系。

### ZilliaxPortraitCardVisual.cs — 肖像展示（行：26）

```csharp
collectionDeckSlot.CardID = GameUtils.TranslateDbIdToCardId(cosmeticModuleCollectionDeckSlot.GetEntityDef().GetTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE), false);
```

从外观模块的 EntityDef 中读取此 tag 值（一个卡牌 DB ID），转换为卡牌 ID 后用于创建可拖拽的 Zilliax 肖像 tile。这允许玩家从外观模块反向追溯到其关联的功能模块卡牌。

### GAME_TAG.cs — 枚举定义（行：2129）

```csharp
ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE = 3470,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE | 3377 | 功能模块 tag——LINKED_FUNCTIONALMOUDLE 从外观模块一侧指向功能模块 |
| ZILLIAX_CUSTOMIZABLE_COSMETICMODULE | 3376 | 外观模块 tag——与功能模块配对使用 |
| ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE | 3450 | 对称 tag——从功能模块指向外观模块的链接 |
| ZILLIAX_CUSTOMIZABLE_SAVED_VERSION | 3477 | 标记最终组合结果是否为已保存的 Zilliax 版本 |

## 值语义

**类型**：卡牌 DB ID（整数引用）

| 值 | 含义 |
|----|------|
| 0 | 无链接——外观模块未关联具体功能模块（或预览模式重置） |
| N（>0） | 关联的功能模块卡牌的 DB ID——表示此外观模块当前链接到哪个功能模块 |

### dbf 记录

8 张卡牌在 CARD_TAG 中配置此 tag。这些是外观模块卡牌，标记它们分别关联了哪些功能模块。
