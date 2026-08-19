# SPELL_SHIELD (4195)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：SPELL_SHIELD 是"法术护盾"标记——推测与抵挡法术效果的护盾机制相关（类似圣盾 Divine Shield 抵挡伤害，Spell Shield 抵挡指向性法术）。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用，dbf 中也无任何记录（CARD_TAG 为 0，无 KEYWORD_TEXT 等）。此 tag 在当前游戏版本中未被任何卡牌或客户端逻辑使用——可能为预留的枚举值，或对应的游戏机制已被其他方式实现。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：771）
```csharp
SPELL_SHIELD = 4195,
```

## 关联 tag

无明确关联 tag（无 dbf 记录，无客户端代码引用可追踪关联）。
