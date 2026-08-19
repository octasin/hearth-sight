# MAXRESOURCES_BLOOD (2188)

> **Tier 2** / **三无 tag** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录 | `_query_card_tag.py` -> 0 cards

## 机制

三无 tag：无客户端消费代码、无 dbf 记录、无 KEYWORD_TEXT 字符串。从名称推断：此 tag 为死亡骑士（Death Knight）职业的血符文（Blood Rune）资源上限。MAXRESOURCES 前缀表明它是某一类资源的最大值限制，"BLOOD"指向死亡骑士的三种符文之一（Blood/Frost/Unholy）。推测用于控制死亡骑士卡组构筑中血符文槽位的最大数量。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：125）
```csharp
MAXRESOURCES_BLOOD = 2188,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAXRESOURCES_FROST | -- | 同类推测——死亡骑士冰霜符文资源上限 |
| MAXRESOURCES_UNHOLY | -- | 同类推测——死亡骑士邪恶符文资源上限 |
| MAXRESOURCES | -- | 推测——通用资源上限 tag，可能与各子类型资源上限相关 |
