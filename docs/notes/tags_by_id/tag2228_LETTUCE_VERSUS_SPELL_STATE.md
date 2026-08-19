# LETTUCE_VERSUS_SPELL_STATE (2228)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

## 机制

从名称推断：LETTUCE_VERSUS_SPELL_STATE（"对抗法术状态"）可能是佣兵战纪（Mercenaries）模式中用于标记对决法术（Versus Spell）状态的 tag。"Versus Spell"可能指佣兵之间对抗时使用的特殊法术技能。该 tag 在客户端 4093 个 .cs 文件中无任何 HasTag/GetTag/SetTag/HasCardTag 调用，dbf 中无任何记录（无 CARD_TAG、无 KEYWORD_TEXT、无 SUBSET_RULE）。此 tag 在游戏中不可观测，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2091）

```csharp
LETTUCE_VERSUS_SPELL_STATE = 2228,
```

## 关联 tag

无明确关联 tag。
