# HALL_OF_FAME (992)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 3 条记录 (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 2 cards

## 机制

从名称推断，HALL_OF_FAME（荣誉室）是炉石的格式/分类关键词标签。KEYWORD_TEXT 提供了 `GLOBAL_KEYWORD_HALL_OF_FAME` / `GLOBAL_KEYWORD_HALL_OF_FAME_TEXT` 的本地化文本键（noteDesc 为空）。

此 tag 在 CARD_TAG 中仅 2 条记录（全部 value=1，`isPowerKeywordTag` 字段为 1），说明仅有极少数卡牌静态设置此 tag 作为关键词标记。

客户端代码中未找到 HasTag/GetTag/SetTag 调用——推测此 tag 主要用于 UI 关键词展示，具体格式分类逻辑由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1475）
```csharp
WILD = 991,
HALL_OF_FAME,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | 全部 value=1, isPowerKeywordTag=1（关键词标记）；2 张卡牌 |
| KEYWORD_TEXT | 1 | noteDesc 为空，文本键 `GLOBAL_KEYWORD_HALL_OF_FAME` → `GLOBAL_KEYWORD_HALL_OF_FAME_TEXT` |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| WILD | 991 | 枚举中相邻定义——WILD 和 HALL_OF_FAME 均为格式/分类相关标签 |
