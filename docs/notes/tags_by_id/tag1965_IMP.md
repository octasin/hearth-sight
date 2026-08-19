# IMP (1965)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 2 call sites
> 🟡 部分可见 | `_query_dbf_tag.py` → 117 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 117 cards

## 机制

小鬼（Imp）随从类型标记——此 tag 将卡牌分类为"小鬼"种族/类型。客户端消费代码仅用于**收藏管理器的搜索过滤**：当玩家在卡牌收藏中搜索"小鬼"时，`CollectibleCardFilter` 通过 `HasCardTag(GAME_TAG.IMP)` 匹配带有此 tag 的卡牌，同时配合 `FindTextInCard` 做文本兜底搜索。

此 tag 的作用本质是**随从类型分类**——类似 MURLOC、BEAST、DEMON 等种族 tag 的机制。117 张卡牌配置此 tag，表明"小鬼"是一个被大量使用的随从类型。所有记录均为纯 CARD_TAG（isReferenceTag=0, isPowerKeywordTag=0），值统一为 1——简单的成员标记，不含引用或关键词语义。

### 值的来源

值由 dbf 静态配置——117 张卡牌在 CARD_TAG 中标记为 IMP，值统一为 1。写入方由服务端/dbf 控制，客户端只读。

### 生命周期

静态标记——卡牌在构造时即带有此 tag，对局中不会改变。主要用于客户端 UI 层面的搜索和筛选功能。

## 代码引用

### CollectibleCardFilter.cs — 搜索关键词匹配（行：519-523）

```csharp
if (token == imp)
{
    Filter<CollectibleCard> item7 = new Filter<CollectibleCard>(
        (CollectibleCard card) => card.HasCardTag(GAME_TAG.IMP) || card.FindTextInCard(imp));
    collection.Add(item7);
    return collection;
}
```

当搜索关键词匹配到"小鬼"（imp）时，创建过滤器：检查卡牌是否有 IMP tag，或在卡牌文本中搜索"imp"字符串。两者 OR 关系——tag 匹配或文本匹配任一为真即包含此卡牌。

### CollectibleCardFilter.cs — 本地化搜索字符串匹配（行：704-714）

```csharp
string b11 = GameStrings.Get("GLUE_COLLECTION_MANAGER_SEARCH_IMP");
// ...
else if (value == b11)
{
    Filter<CollectibleCard> item11 = new Filter<CollectibleCard>(
        (CollectibleCard card) => card.HasCardTag(GAME_TAG.IMP));
    collection.Add(item11);
}
```

当本地化搜索字符串匹配到收藏管理器中的"小鬼"关键词时，仅通过 `HasCardTag(GAME_TAG.IMP)` 过滤——不在此分支做文本搜索。搜索字符串来自 `GLUE_COLLECTION_MANAGER_SEARCH_IMP` 本地化键。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| WHELP | 1932 | 同模式——另一随从类型分类 tag，在收藏搜索中用法相同 |
| DEMON | - | 推测小鬼的父种族——小鬼通常也是恶魔（DEMON），IMP 可能是 DEMON 的子类型 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不是小鬼 |
| 1 | 是小鬼（Imp 随从类型） |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 117 | 值统一为 1，isReferenceTag 0 条，isPowerKeywordTag 0 条 |

117 张卡牌标记为 IMP，是所有随从类型分类 tag 中使用量较大的一个。所有记录均为简单标记（非引用、非关键词），仅用于客户端收藏搜索筛选。
