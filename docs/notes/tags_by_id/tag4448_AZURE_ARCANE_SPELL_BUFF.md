# AZURE_ARCANE_SPELL_BUFF (4448)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无卡牌记录

## 机制

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，也无 enum_only 引用。从名称推断：推测与"Azure"（蔚蓝）系列的奥术法术增益（Arcane Spell Buff）机制相关，可能用于标记或控制奥术法术的增益数值。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2009）
```csharp
AZURE_ARCANE_SPELL_BUFF = 4448,
```

## dbf 数据

无 dbf 记录——此 tag 不在任何卡牌的 CARD_TAG 中，也不在任何其他 dbf asset 中。

## 关联 tag

无明确关联 tag。
