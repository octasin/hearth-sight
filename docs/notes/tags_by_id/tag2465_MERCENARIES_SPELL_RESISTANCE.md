# MERCENARIES_SPELL_RESISTANCE (2465)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 22 条记录 (CARD_TAG 21 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 21 cards

## 机制

标记实体对某派系法术有抵抗——受到该派系法术伤害时减免部分伤害。

佣兵模式中存在派系克制系统：MERCENARIES_SPELL_RESISTANCE 是一个二元标记（有/没有抵抗），与 MERCENARIES_SPELL_WEAKNESS（2464，弱点增伤）构成对称概念。具体的抵抗派系由 `SPELL_RESISTANCE_*` 系列 tag 指定（SPELL_RESISTANCE_ARCANE=2138、SPELL_RESISTANCE_FIRE=2139、SPELL_RESISTANCE_FROST=2140、SPELL_RESISTANCE_NATURE=2141、SPELL_RESISTANCE_HOLY=2142、SPELL_RESISTANCE_SHADOW=2143、SPELL_RESISTANCE_FEL=2144）。

抵抗减伤倍率的具体数值计算在服务端，客户端代码不可得。写入方未在客户端代码中——dbf 中有 21 条记录，值均为 1、`isReferenceTag=1`，均为引用 tag，对局中不变化。

KEYWORD_TEXT 中此 tag 对应关键词名 `GLOBAL_KEYWORD_SPELLRESISTANCE_MERC`（文本键 `GLOBAL_KEYWORD_SPELLRESISTANCE_MERC_TEXT`），在游戏中显示为佣兵法术抵抗关键词。

dbf 中 RESISTANCE（21 条）记录数显著多于 WEAKNESS（2 条），提示在佣兵模式设计上抵抗比弱点更常见——可能大部分佣兵默认无弱点、只需显式标记抵抗。此不对称性是否由设计意图还是数据不完整导致，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：871）
```csharp
// Token: 0x04010B29 RID: 68393
MERCENARIES_SPELL_RESISTANCE,
```

此 enum 值紧接 `MERCENARIES_SPELL_WEAKNESS = 2464`，按 C# enum 递增规则隐式值为 2465。

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 21 | 21 张卡牌，值均为 1，全部 `isReferenceTag=1`，均为引用 tag |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLRESISTANCE_MERC` / `GLOBAL_KEYWORD_SPELLRESISTANCE_MERC_TEXT`——佣兵模式"法术抵抗"关键词 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MERCENARIES_SPELL_WEAKNESS | 2464 | 同属佣兵法术克制系统——弱点（Weakness）的对称面（增伤）。两者为相邻 enum 定义（2464/2465） |
| SPELL_RESISTANCE_ARCANE | 2138 | 指定抵抗派系为奥术——MERCENARIES_SPELL_RESISTANCE 标记"有抵抗"，SPELL_RESISTANCE_* 指定"抵抗什么" |
| SPELL_RESISTANCE_FIRE | 2139 | 指定抵抗派系为火焰 |
| SPELL_RESISTANCE_FROST | 2140 | 指定抵抗派系为冰霜 |
| SPELL_RESISTANCE_NATURE | 2141 | 指定抵抗派系为自然 |
| SPELL_RESISTANCE_HOLY | 2142 | 指定抵抗派系为神圣 |
| SPELL_RESISTANCE_SHADOW | 2143 | 指定抵抗派系为暗影 |
| SPELL_RESISTANCE_FEL | 2144 | 指定抵抗派系为邪能 |

