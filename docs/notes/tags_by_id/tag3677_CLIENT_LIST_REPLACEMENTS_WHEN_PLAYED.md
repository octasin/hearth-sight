# CLIENT_LIST_REPLACEMENTS_WHEN_PLAYED (3677)

> **Tier 2** | `_query_tag_index.py` -- 无客户端代码 | `_query_dbf_tag.py` -- 0 records
> `_query_card_tag.py` -- 0 cards
> **三无 tag** -- 无代码、无 dbf、无字符串

## 机制

从名称推断："CLIENT_LIST_REPLACEMENTS_WHEN_PLAYED" 推测是客户端在卡牌打出时用于显示替换效果列表的标记。可能用于展示一张卡牌打出时替换了哪些其他卡牌（例如变换、进化等效果生成的替代列表）。"CLIENT_LIST" 前缀暗示这是一个客户端显示用的列表型数据——可能与客户端缓存或预计算相关。

客户端 4093 个 .cs 文件中无任何对该 tag 的引用。dbf 也无记录。写入和行为完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：未知）
```csharp
CLIENT_LIST_REPLACEMENTS_WHEN_PLAYED = 3677,
```

## 关联 tag

无明确关联 tag。
