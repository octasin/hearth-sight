# START_OF_GAME_KEYWORD (968)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 95 条记录 (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 94 cards

## 机制

从名称和 KEYWORD_TEXT（noteDesc="Start of Game"）推断，START_OF_GAME_KEYWORD 是"对局开始时"效果的关键词标签。KEYWORD_TEXT 提供了 `GLOBAL_KEYWORD_START_OF_GAME` / `GLOBAL_KEYWORD_START_OF_GAME_TEXT` 的本地化文本键。

此 tag 在 CARD_TAG 中记录了 94 张卡牌（全部 value=1，布尔型），其中 72 条标记为 `isPowerKeywordTag`（游戏内关键词），32 条标记为 `isReferenceTag`（引用）。注意同一卡牌可同时具有两个标记，两者非互斥（72 + 32 > 94）。

客户端代码中未找到 HasTag/GetTag/SetTag 调用——推测此 tag 的对局开始效果触发和结算由服务端处理。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：791）
```csharp
START_OF_GAME_KEYWORD = 968,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 94 | 全部 value=1（布尔开启）；72 条 isPowerKeywordTag，32 条 isReferenceTag（同一卡牌可同时具有两者） |
| KEYWORD_TEXT | 1 | noteDesc="Start of Game"，文本键 `GLOBAL_KEYWORD_START_OF_GAME` → `GLOBAL_KEYWORD_START_OF_GAME_TEXT` |

## 关联 tag

无明确关联 tag。
