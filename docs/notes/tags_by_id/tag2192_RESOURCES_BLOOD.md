# RESOURCES_BLOOD (2192)

> **Tier 2** / **三无 tag** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录 | `_query_card_tag.py` -> 0 cards

## 机制

三无 tag：无客户端消费代码、无 dbf 记录、无 KEYWORD_TEXT 字符串。从名称推断：此 tag 表示死亡骑士（Death Knight）职业当前血符文（Blood Rune）资源数量。与 MAXRESOURCES_BLOOD (2188) 配对——前者为上限，此为当前值。推测用于追踪死亡骑士在游戏中可用血符文槽位的数量，与冰霜 (FROST 2193) 和邪恶 (UNHOLY 2194) 符文共同构成死亡骑士三符文资源系统。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：197）
```csharp
RESOURCES_BLOOD = 2192,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAXRESOURCES_BLOOD | 2188 | 配对——血符文资源上限，与当前值成对 |
| RESOURCES_FROST | 2193 | 同类——冰霜符文资源数量，同一符文系统 |
| RESOURCES_UNHOLY | 2194 | 同类——邪恶符文资源数量，同一符文系统 |
| RESOURCES | 26 | 同类推测——通用资源数量 tag，可能为符文系统的基础 tag |
