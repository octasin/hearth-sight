# RESOURCES_DEATH (2195)

> **Tier 2** / **三无 tag** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录 | `_query_card_tag.py` -> 0 cards

## 机制

三无 tag：无客户端消费代码、无 dbf 记录、无 KEYWORD_TEXT 字符串。从名称推断：此 tag 为死亡骑士（Death Knight）符文系统的基础资源 tag，可能泛指死亡骑士符文资源的总量或某种全局符文计数。与 RESOURCES_BLOOD (2192)、RESOURCES_FROST (2193)、RESOURCES_UNHOLY (2194) 同属三符文体系，但 DEATH 作为通称可能具有更广泛/汇总的语义。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：203）
```csharp
RESOURCES_DEATH,
```
注意：枚举值隐式自增为 2195（前一项 RESOURCES_UNHOLY 隐式为 2194）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RESOURCES_BLOOD | 2192 | 同类——血符文资源，同属死亡骑士符文系统 |
| RESOURCES_FROST | 2193 | 同类——冰霜符文资源，同属死亡骑士符文系统 |
| RESOURCES_UNHOLY | 2194 | 同类——邪恶符文资源，同属死亡骑士符文系统 |
| RESOURCES | 26 | 同类推测——通用资源数量 tag |
| RESOURCES_USED | 25 | 同类推测——已使用资源数量 tag |
