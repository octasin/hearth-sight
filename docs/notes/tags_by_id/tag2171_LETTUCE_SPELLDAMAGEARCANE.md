# LETTUCE_SPELLDAMAGEARCANE (2171)

> **Tier 2** / **三无 tag** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录 | `_query_card_tag.py` -> 0 cards

## 机制

三无 tag：无客户端消费代码、无 dbf 记录、无 KEYWORD_TEXT 字符串。从名称推断：此 tag 标记炉石佣兵战纪（Lettuce/Mercenaries）模式中的奥术法术伤害（Arcane Spell Damage），配合佣兵法术伤害系统使用。推测为服务端运行时计算的数值 tag，用于记录某个佣兵或角色的奥术法术伤害加成。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：833）
```csharp
LETTUCE_SPELLDAMAGEARCANE = 2171,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_SPELLDAMAGEFEL | 2172 | 相邻枚举值，同为佣兵法伤子类型标记（邪能） |
| LETTUCE_KEYWORD_SPELL_COMBO | -- | 相邻枚举值，同属佣兵关键词/法伤区域 |
