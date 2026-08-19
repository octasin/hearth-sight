# KINDRED (4028)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 31 条记录 (CARD_TAG.json, KEYWORD_TEXT.json)
> `_query_card_tag.py` → 30 cards

## 机制

从名称和 KEYWORD_TEXT 推断，KINDRED 是"同族（Kindred）"关键词。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Kindred"，关键词文本键为 `GLOBAL_KEYWORD_KINDRED_TEXT`。

CARD_TAG 数据显示 30 张卡牌带有此 tag，全部值为 1（布尔标记），其中 28 张标记为 `isPowerKeywordTag`（法力关键词）。这与此 tag 作为关键词标记的一致性很高 -- 卡牌在模板中预设此 tag 来声明自己具有 Kindred 关键词。2 张卡牌的 `isReferenceTag` 为 1，可能指向关联卡牌。

客户端代码不可得，关键词具体效果（何种同族机制、触发条件等）由服务端实现。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：2187）
```csharp
KINDRED = 4028,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 30 | 全部值 = 1（布尔），28 张 isPowerKeywordTag，2 张 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_KINDRED_TEXT`，m_noteDesc 为 "Kindred" |

## 关联 tag

无明确关联 tag。
