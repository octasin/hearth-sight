# CORRUPT (1524)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 42 records (CARD_TAG 39 + KEYWORD_TEXT 1 + SUBSET_RULE 2)
> `_query_card_tag.py` → 39 cards

## 机制

从名称推断：CORRUPT（"腐蚀"）是炉石的扩展关键词机制。具有"CORRUPT"关键词的卡牌在手牌中时，如果玩家使用了一张费用更高的卡牌，则此卡牌会被"腐蚀"并转化为更强的形态。CORRUPT 是表示卡牌具有腐蚀能力的关键词 tag（与表示"已被腐蚀"的 CORRUPTED tag 不同）。

CARD_TAG 中 39 张卡牌全部 value=1，其中 36 条为 isPowerKeywordTag（卡牌自身关键词）。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_CORRUPT`。SUBSET_RULE 有 2 条记录（subsetId 13375 和 8606），用于卡牌子集筛选。

客户端代码不可得——4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。腐蚀的触发条件检测（手牌中打出更高费卡牌）和转化逻辑均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1611）

```csharp
CORRUPT = 1524,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 39 | 全部 value=1（布尔型关键词）；36 条 isPowerKeywordTag，3 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_CORRUPT`，本地化文本键 `GLOBAL_KEYWORD_CORRUPT_TEXT` |
| SUBSET_RULE | 2 | subsetId 13375（规则类型 1，按 tagId=1524 min=1 max=1 筛选）和 subsetId 8606（同上） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CORRUPTED | 681 | 腐蚀后的状态标记——CORRUPT 表示"可被腐蚀"，CORRUPTED 表示"已被腐蚀" |
| CORRUPTED_CARD | 1551 | 腐蚀后的替换卡牌引用——指向腐蚀转化后的卡牌 ID |
