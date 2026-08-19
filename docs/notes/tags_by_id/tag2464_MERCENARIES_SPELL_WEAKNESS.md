# MERCENARIES_SPELL_WEAKNESS (2464)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 3 条记录 (CARD_TAG 2 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 2 cards

## 机制

标记实体对某派系法术有弱点——受到该派系法术伤害时承受额外伤害。

佣兵模式中存在派系克制系统：佣兵可能对特定派系的法术有弱点（Weakness）或抵抗（Resistance）。MERCENARIES_SPELL_WEAKNESS 是一个二元标记（有/没有弱点）。具体的弱点派系由 `SPELL_WEAKNESS_*` 系列 tag 指定（SPELL_WEAKNESS_ARCANE=2145、SPELL_WEAKNESS_FIRE=2146、SPELL_WEAKNESS_FROST=2147、SPELL_WEAKNESS_NATURE=2148、SPELL_WEAKNESS_HOLY=2149、SPELL_WEAKNESS_SHADOW=2150、SPELL_WEAKNESS_FEL=2151）。

弱点增伤倍率的具体数值计算在服务端，客户端代码不可得。写入方未在客户端代码中——dbf 中只有 2 条记录（cardId 86469, 86554），值均为 1、`isReferenceTag=1`，均为静态标记，对局中不变化。

KEYWORD_TEXT 中此 tag 对应关键词名 `GLOBAL_KEYWORD_SPELLWEAKNESS_MERC`（文本键 `GLOBAL_KEYWORD_SPELLWEAKNESS_MERC_TEXT`），在游戏中显示为佣兵法术弱点关键词。

dbf 仅 2 条记录的稀疏使用量意味着此 tag 可能不是佣兵通用机制的主入口——大部分使用场景可能由 `SPELL_WEAKNESS_*` 独立处理，或由服务端运行时计算。MERCENARIES_SPELL_WEAKNESS 与 MERCENARIES_SPELL_RESISTANCE 是否可在同一实体上共存，客户端代码不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：869）
```csharp
// Token: 0x04010B28 RID: 68392
MERCENARIES_SPELL_WEAKNESS = 2464,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | cardId 86469, 86554，值均为 1，`isReferenceTag=1`，均为引用 tag |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLWEAKNESS_MERC` / `GLOBAL_KEYWORD_SPELLWEAKNESS_MERC_TEXT`——佣兵模式"法术弱点"关键词 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MERCENARIES_SPELL_RESISTANCE | 2465 | 同属佣兵法术克制系统——抵抗（Resistance）的对称面（减伤）。两者为相邻 enum 定义（2464/2465） |
| SPELL_WEAKNESS_ARCANE | 2145 | 指定弱点派系为奥术——MERCENARIES_SPELL_WEAKNESS 标记"有弱点"，SPELL_WEAKNESS_* 指定"对什么弱" |
| SPELL_WEAKNESS_FIRE | 2146 | 指定弱点派系为火焰 |
| SPELL_WEAKNESS_FROST | 2147 | 指定弱点派系为冰霜 |
| SPELL_WEAKNESS_NATURE | 2148 | 指定弱点派系为自然 |
| SPELL_WEAKNESS_HOLY | 2149 | 指定弱点派系为神圣 |
| SPELL_WEAKNESS_SHADOW | 2150 | 指定弱点派系为暗影 |
| SPELL_WEAKNESS_FEL | 2151 | 指定弱点派系为邪能 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无弱点标记 |
| 1 | 存在法术弱点（配合 SPELL_WEAKNESS_* 确定具体派系） |
