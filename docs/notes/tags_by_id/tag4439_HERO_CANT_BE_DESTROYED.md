# HERO_CANT_BE_DESTROYED (4439)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无卡牌记录

## 机制

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，也无 enum_only 引用。从名称推断：推测是一个布尔型 tag，标记英雄不可被摧毁（类似免疫但仅针对摧毁效果）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2013）
```csharp
HERO_CANT_BE_DESTROYED = 4439,
```

## dbf 数据

无 dbf 记录——此 tag 不在任何卡牌的 CARD_TAG 中，也不在任何其他 dbf asset 中。

## 关联 tag

无明确关联 tag。
