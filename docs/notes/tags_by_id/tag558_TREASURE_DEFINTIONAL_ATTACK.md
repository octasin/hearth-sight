# TREASURE_DEFINTIONAL_ATTACK (558)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 可能与宝藏（Treasure）卡牌中"定义性攻击"（Defintional Attack）概念有关——可能标记一张宝藏卡牌的攻击力由其定义决定（而非来源于普通卡牌数据）。

"Defintional"可能是"Definitive"或"Definitional"的拼写变体，意味着此攻击值是"定义性的"——即该宝藏卡牌的攻击力在定义时就固定了，不随普通 buff 机制变化。

推测此 tag 用于冒险模式/地下城模式中的宝藏卡牌——这些卡牌往往有特殊的属性计算方式。

此 tag 在客户端 C# 代码中无任何 HasTag/GetTag/SetTag 调用，仅存在于枚举定义中。值的写入和读取逻辑推测完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
TREASURE_DEFINTIONAL_ATTACK,
```

## 关联 tag

无明确关联 tag。可能与宝藏体系相关的 tag 有关联，但无代码证据。
