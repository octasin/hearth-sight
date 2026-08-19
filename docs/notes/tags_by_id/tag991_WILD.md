# WILD (991)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards

## 机制

从名称和 KEYWORD_TEXT 数据推断，WILD 是卡牌的"狂野"格式标记关键词。在炉石中，"狂野"指代所有已发布扩展包的卡牌均可使用的游戏格式（Wild format），与仅包含近年扩展包的"标准"格式（Standard format）相对。

CARD_TAG 中无记录——此 tag 不在任何卡牌的 CARD_TAG 中，仅存在于 KEYWORD_TEXT（关键词文本键 `GLOBAL_KEYWORD_WILD` / `GLOBAL_KEYWORD_WILD_TEXT`），说明它纯粹是一个 UI 关键词标记而非卡牌能力 tag。客户端代码中未找到 HasTag/GetTag/SetTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1473）
```csharp
WILD = 991,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_WILD` → `GLOBAL_KEYWORD_WILD_TEXT`，noteDesc="Wild" |

此 tag 不在任何卡牌的 CARD_TAG 中，仅出现在 KEYWORD_TEXT 中，属于 UI 关键词展示标签。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HALL_OF_FAME | 992 | 枚举中相邻定义——WILD 和 HALL_OF_FAME 均为格式/分类相关标签 |
