# SPELL_WEAKNESS_FEL (2151)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 7 条记录 (CARD_TAG 6 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 6 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"邪能法术弱点"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Fel Weakness"，`m_name` 为 `GLOBAL_KEYWORD_SPELLWEAKNESS_FEL`，确认其为"邪能弱点"关键词。推测：带有此 tag 的随从受到邪能派系法术的伤害增加。

CARD_TAG 中全部 6 条记录均为 `isReferenceTag: 1`、值为 1，表明其为布尔型引用 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
SPELL_WEAKNESS_FEL = 2151,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 6 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLWEAKNESS_FEL` — 关键词文本键名，tooltipInitOrder: 37000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_FEL | 2144 | 相反机制：抗性对应减伤，弱点对应易伤。均为邪能派系 |
| SPELL_WEAKNESS_ARCANE | 2145 | 同系列法术弱点 tag（ID 范围 2145-2151），奥术对应 |
| SPELL_WEAKNESS_SHADOW | 2150 | 同系列（相邻枚举值），暗影对应 |
| SPELL_WEAKNESS_HOLY | 2149 | 同系列，神圣对应 |

此系列覆盖七种法术派系弱点（2145-2151），与 RESISTANCE 系列（2138-2144）完全对称。
