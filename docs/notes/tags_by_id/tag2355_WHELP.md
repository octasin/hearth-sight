# WHELP (2355)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 2 call sites
> `_query_dbf_tag.py` → 45 records (CARD_TAG.json) | `_query_card_tag.py` → 45 cards
> 🟡 部分可见

## 机制

WHELP 是一个实体分类标记 tag，用于标识"雏龙"类型的卡牌。从名称推断，雏龙可能是龙族的一个子类型。在客户端代码中，此 tag 仅用于卡牌收藏搜索和过滤——未发现对局中的游戏逻辑消费。

客户端在 `CollectibleCardFilter.cs` 的收藏搜索功能中，通过 `HasCardTag(GAME_TAG.WHELP)` 检查卡牌是否属于雏龙类型。当玩家在收藏管理界面搜索"雏龙"时，客户端既检查卡牌是否持有此 tag，也检查卡牌文本中是否包含"雏龙"关键词——两者取并集（OR）。

### 值的来源

45 张卡牌在 `CARD_TAG.json` 中标记为 `WHELP = 1`，由 dbf 静态配置决定。运行时服务端根据此配置设置实体 tag 值。

### 生命周期

对局开始前由服务端根据 dbf 写入，对局中不变。客户端仅在收藏搜索和分类筛选时读取此 tag。服务端是否在对局中使用此 tag 触发游戏效果（如龙族协同），客户端代码中未发现相关逻辑。

## 代码引用

### CollectibleCardFilter.cs — 搜索过滤（行：515）

```csharp
if (token == whelp)
{
    Filter<CollectibleCard> item6 = new Filter<CollectibleCard>(
        (CollectibleCard card) => card.HasCardTag(GAME_TAG.WHELP)
            || card.FindTextInCard(whelp));
    collection.Add(item6);
    return collection;
}
```

收藏搜索中，当用户输入"雏龙"关键词时，创建过滤器：拥有 `WHELP` tag 的卡牌**或**卡牌文本中包含"雏龙"文字的卡牌均匹配。同一代码段中 `IMP`（小鬼）tag 使用完全相同的模式。

### CollectibleCardFilter.cs — tag 关键词搜索（行：707）

```csharp
if (value == b10)
{
    Filter<CollectibleCard> item10 = new Filter<CollectibleCard>(
        (CollectibleCard card) => card.HasCardTag(GAME_TAG.WHELP));
    collection.Add(item10);
}
```

收藏搜索的另一条路径：当搜索匹配到本地化字符串 `GLUE_COLLECTION_MANAGER_SEARCH_WHELP` 对应的值时，使用 `HasCardTag(GAME_TAG.WHELP)` 进行精确 tag 匹配过滤（此路径不含文本搜索）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMP | 1965 | 同模式——搜索过滤中与 WHELP 相邻，使用相同的 HasCardTag + FindTextInCard 模式 |
| CARDRACE | 200 | 推测关联——雏龙通常是龙族单位，但客户端代码中未发现 WHELP 和 CARDRACE 的直接交互 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 该卡牌属于雏龙类型 |
| 0 或不存在 | 不属于雏龙 |

## dbf

- **CARD_TAG.json**：45 条记录，全部值为 1（标记 45 张卡牌为雏龙类型）。无其他 dbf 来源。
