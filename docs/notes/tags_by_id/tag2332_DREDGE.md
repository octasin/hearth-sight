# DREDGE (2332)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 40 条记录 (CARD_TAG 38 + KEYWORD_TEXT 1 + SUBSET_RULE 1)
> `_query_card_tag.py` → 38 cards

## 机制

DREDGE（"打捞"）是炉石标准模式的关键词机制。从名称和 dbf 数据推断：具有 DREDGE 的卡牌允许玩家查看牌库底部的若干张卡牌，并选择其中一张放置到牌库顶部。这是"探寻"（Discover）机制的一种变体，区别在于 DREDGE 操作的是己方牌库底部。

dbf 数据显示 38 张卡牌在 CARD_TAG 中配置了此 tag（全部 value=1，布尔型关键词），仅 4 条为 isReferenceTag（11%），0 条 isPowerKeywordTag——说明此 tag 主要通过非引用方式获得。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_DREDGE`。另有 1 条 SUBSET_RULE 记录，用于按 DREDGE=1 筛选卡牌子集。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。打捞动作的 UI 交互和牌库操作由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1655）

```csharp
DREDGE = 2332,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 38 | 全部 value=1（布尔型关键词）；4 条 isReferenceTag，0 条 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_DREDGE`，本地化文本键 `GLOBAL_KEYWORD_DREDGE_TEXT`，备注 "Dredge"，tooltip 初始化顺序 130000 |
| SUBSET_RULE | 1 | 按 tagId=2332 min=1 max=1 筛选（选取 DREDGE 卡牌的子集） |

## 关联 tag

无明确关联 tag。
