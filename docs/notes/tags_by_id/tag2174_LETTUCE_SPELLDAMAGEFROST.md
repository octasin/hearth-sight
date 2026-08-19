# LETTUCE_SPELLDAMAGEFROST (2174)

> **Tier 2** / **三无 tag** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录 | `_query_card_tag.py` -> 0 cards

## 机制

三无 tag：无客户端消费代码、无 dbf 记录、无 KEYWORD_TEXT 字符串。从名称推断：此 tag 标记炉石佣兵战纪（Lettuce/Mercenaries）模式中的冰霜法术伤害（Frost Spell Damage），配合佣兵法术伤害系统使用。与 ARCANE (2171)、FEL (2172)、FIRE (2173)、HOLY (2175) 等同类 tag 构成按法术学派的伤害子类型体系。推测为服务端运行时计算的数值 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：839）
```csharp
LETTUCE_SPELLDAMAGEFROST,
```
注意：枚举值隐式自增为 2174（前一项 LETTUCE_SPELLDAMAGEFIRE 隐式为 2173）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_SPELLDAMAGEARCANE | 2171 | 同类——佣兵法术伤害子类型（奥术） |
| LETTUCE_SPELLDAMAGEFEL | 2172 | 同类——佣兵法术伤害子类型（邪能） |
| LETTUCE_SPELLDAMAGEFIRE | 2173 | 同类——佣兵法术伤害子类型（火焰） |
| LETTUCE_SPELLDAMAGEHOLY | 2175 | 同类——佣兵法术伤害子类型（神圣） |
