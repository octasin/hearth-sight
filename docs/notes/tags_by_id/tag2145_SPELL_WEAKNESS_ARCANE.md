# SPELL_WEAKNESS_ARCANE (2145)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 18 条记录 (CARD_TAG 17 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 17 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"奥术法术弱点"关键词标记。与法术抗性（SPELL_RESISTANCE）系列不同，SPELL_WEAKNESS 表示对特定派系法术的**易伤**（受到的伤害增加）。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Arcane Weakness"，`m_name` 为 `GLOBAL_KEYWORD_SPELLWEAKNESS_ARCANE`，确认其对应游戏内的"奥术弱点"关键词。推测：带有此 tag 的随从受到奥术派系法术的伤害增加。

CARD_TAG 中全部 17 条记录均为 `isReferenceTag: 1`、值为 1，表明其为布尔型引用 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
SPELL_WEAKNESS_ARCANE = 2145,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 17 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLWEAKNESS_ARCANE` — 关键词文本键名，tooltipInitOrder: 31000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_ARCANE | 2138 | 相反机制：抗性对应减伤，弱点对应易伤。均为奥术派系 |
| SPELL_RESISTANCE_FIRE | 2139 | 同属法术派系交互 tag 集群（抗性+弱点系列） |

推测 SPELL_WEAKNESS 是一个与 SPELL_RESISTANCE 对应的反义词系列，后续可能有 SPELL_WEAKNESS_FIRE、SPELL_WEAKNESS_FROST 等（但当前批次中仅见此一个 WEAKNESS tag）。
