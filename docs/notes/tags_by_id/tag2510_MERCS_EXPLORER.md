# MERCS_EXPLORER (2510)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 6 条记录 (CARD_TAG 4 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 1) | `_query_card_tag.py` → 4 cards

## 机制

标记卡牌属于佣兵模式（Mercenaries）中的"探险者"（Explorer）阵营。探险者是一个队伍流派，包含雷诺（Reno）、布莱恩（Brann）、伊莉丝（Elise）、芬利（Finley）等角色以及融合探险者（Amalgam Explorer）。

阵营 tag 的存在暗示有基于阵营判定的协同效果（如"如果你的队伍中有探险者"类效果），但具体效果规则在客户端代码中不可验证——客户端代码不可得，写入由服务端控制。

dbf 中 4 张卡牌持有此 tag，值均为 1、`isReferenceTag=1`，全为引用 tag。阵营 tag 通常为静态 dbf 属性——在卡牌定义时预设，对局中不变化。此外有 1 条 MODIFIED_LETTUCE_ABILITY_CARD_TAG 记录（`m_modifiedLettuceAbilityValueId=923`），表示佣兵技能修改数据中也引用了此 tag。

KEYWORD_TEXT 中此 tag 对应 `GLOBAL_KEYWORD_EXPLORER_MERC` / `GLOBAL_KEYWORD_EXPLORER_MERC_TEXT`（文本描述了探险者成员列表）。游戏内还有 `GLOBAL_MERCENARY_FACTION_EXPLORER` 字符串可能用于阵营 UI 显示。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：875）
```csharp
// Token: 0x04010B2E RID: 68398
MERCS_EXPLORER = 2510,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 4 | cardId 90300, 91438-91440，值均为 1，全部 `isReferenceTag=1` |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_EXPLORER_MERC` / `GLOBAL_KEYWORD_EXPLORER_MERC_TEXT`——"Explorers include: Reno, Brann, Elise, Finley and Amalgam Explorer." |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 1 | `m_modifiedLettuceAbilityValueId=923`，佣兵技能修改数据引用 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MERCS_BENCH | 2570 | 同枚举区域（行 873），同为佣兵模式 tag。两者为相邻定义但无代码证据表明语义关联——分别为"阵营"和"板凳能力"两个独立机制 |
