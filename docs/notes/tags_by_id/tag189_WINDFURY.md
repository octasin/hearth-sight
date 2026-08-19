# WINDFURY (189)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 5 files, 5 call sites
> `_query_dbf_tag.py` → 247 records (CARD_TAG 233 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 4 + SUBSET_RULE 9) | `_query_card_tag.py` → 233 cards

## 机制

WINDFURY 是一个关键词 tag，赋予随从一回合攻击两次的能力。这是炉石最经典的关键词之一。值类型为布尔——1 表示具有风怒，0 或不设此 tag 表示无双击能力。

客户端在以下场景中消费 WINDFURY：
1. `EntityBase.HasWindfury()` 封装方法供各系统查询
2. TooltipPanelManager 在卡牌提示中显示风怒关键词文本和描述（来自 KEYWORD_TEXT 的 `GLOBAL_KEYWORD_WINDFURY` 文本键）
3. TutorialKeywordManager 在教程模式中为有风怒的卡牌设置关键词提示面板
4. BattlegroundsZilliaxCardTextBuilder 在酒馆战棋奇利亚斯卡牌文本中，根据模块 ID 映射风怒关键词
5. RewindGameSpellController 将 WINDFURY 列入优先级 tag 列表，确保回滚时关键词状态优先恢复

值完全由服务端通过 power 脚本控制。客户端只读不写。

### 值的来源

dbf 静态数据：233 张卡牌在 CARD_TAG 中预设有 WINDFURY=1（120 条为引用 tag，118 条为关键词 tag）。还有 4 条 MODIFIED_LETTUCE_ABILITY_CARD_TAG 记录（佣兵模式能力值变体）和 9 条 SUBSET_RULE 记录（用于卡牌子集筛选）。

KEYWORD_TEXT 提供了游戏内的本地化文本：名称 `GLOBAL_KEYWORD_WINDFURY`，描述 `GLOBAL_KEYWORD_WINDFURY_TEXT`，tooltip 初始化顺序为 43000。

### 生命周期

- **写入**：服务端通过 battlecry/spell 效果赋予，或从 dbf 静态加载
- **读取**：各处 UI/tooltip 系统读取来显示关键词面板和提示
- **变化**：对局中可被赋予（buff）或被移除（沉默）
- **持久性**：永久持续直到被移除或离开战场

## 代码引用

### EntityBase.cs — `HasWindfury()`（行：923-926）

```csharp
public bool HasWindfury()
{
    return this.GetTag(GAME_TAG.WINDFURY) > 0;
}
```

简洁的封装方法。与 `IsSilenced()` 使用 HasTag 不同，这里用 `GetTag > 0`——MEGA_WINDFURY (值可能在 >1 时表示多次攻击) 的设计可能影响了此处的判断方式。但实际 CARD_TAG 数据中 WINDFURY 值始终为 1。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：185-207）

```csharp
private List<GAME_TAG> GetPriorityTagsList()
{
    List<GAME_TAG> list = new List<GAME_TAG>
    {
        GAME_TAG.ZONE,
        GAME_TAG.ZONE_POSITION,
        GAME_TAG.DAMAGE,
        GAME_TAG.HEALTH,
        GAME_TAG.ATK,
        GAME_TAG.SILENCED,
        GAME_TAG.IMMUNE,
        GAME_TAG.DIVINE_SHIELD,
        GAME_TAG.TAUNT,
        GAME_TAG.REBORN,
        GAME_TAG.DEATHRATTLE,
        GAME_TAG.LIFESTEAL,
        GAME_TAG.TRIGGER_VISUAL,
        GAME_TAG.POISONOUS,
        GAME_TAG.BATTLECRY,
        GAME_TAG.SPELLPOWER,
        GAME_TAG.RUSH,
        GAME_TAG.WINDFURY,
        GAME_TAG.ELUSIVE,
        GAME_TAG.CANT_BE_TARGETED_BY_HERO_POWERS,
```

时光倒流法术的优先级 tag 列表中，WINDFURY 位于 RUSH 之后、ELUSIVE 之前。与相邻的 TAUNT、DIVINE_SHIELD、REBORN 等关键词 tag 一同在此列表中。

### TooltipPanelManager.cs — 风怒关键词提示（行：1941-1944）

```csharp
if (tag == GAME_TAG.WINDFURY && num > 1)
{
    return false;
}
```

TooltipPanelManager 的关键词处理逻辑中，风怒有特殊处理：当 WINDFURY 值 > 1 时（即 MEGA_WINDFURY 的情况），不使用标准 WINDFURY tooltip——可能走 MEGA_WINDFURY 的独立提示路径。值 == 1 时，正常显示 `GLOBAL_KEYWORD_WINDFURY` 的 tooltip 面板。

### BattlegroundsZilliaxCardTextBuilder.cs — 奇利亚斯模块映射（行：123-139）

```csharp
{
    109802,
    GAME_TAG.WINDFURY
},
{
    109811,
    GAME_TAG.MAGNETIC
}
```

酒馆战棋奇利亚斯的模块化系统中，模块 ID 109802 映射到 WINDFURY 关键词——选择该模块的奇利亚斯将获得风怒关键词，卡牌描述中显示对应文本。

### TutorialKeywordManager.cs — 教程关键词设置（行：107-122）

```csharp
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.TAUNT);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.STEALTH);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.DIVINE_SHIELD);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.SPELLPOWER);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.ENRAGED);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.CHARGE);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.BATTLECRY);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.FROZEN);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.FREEZE);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.WINDFURY);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.SECRET);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.DEATHRATTLE);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.OVERLOAD);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.COMBO);
```

教程模式中，每个关键词都通过 `SetupKeywordPanelIfNecessary()` 检查实体是否拥有该 tag，有则设置关键词面板。WINDFURY 在此列表中与 14 个核心关键词并列。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MEGA_WINDFURY | 1207 | 超级风怒（一回合攻击四次）；TooltipPanelManager 中 WINDFURY 值 >1 时不显示标准风怒 tooltip，走独立路径 |
| SILENCED | 188 | 沉默后风怒消失；Rewind 优先级列表中 WINDFURY 位于 SILENCED 之后 |
| TAUNT | 190 | 相邻关键词 tag；TutorialKeywordManager 中在同一设置列表中 |
| DIVINE_SHIELD | 194 | 同 Rewind 优先级列表和 TutorialKeywordManager 列表中的关键词 tag |
| RUSH | 791 | Rewind 优先级列表中 WINDFURY 的前一个 tag |

## 值语义

**类型**：布尔 / 数值

| 值 | 含义 |
|----|------|
| 0 或不设 | 无风怒——每回合攻击一次 |
| 1 | 风怒——每回合可攻击两次 |
| >1 | 超级风怒（MEGA_WINDFURY 1207）——TooltipPanelManager 中走独立提示路径 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 233 | 233 张卡牌挂 WINDFURY=1（120 isReferenceTag, 118 isPowerKeywordTag） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_WINDFURY` / `GLOBAL_KEYWORD_WINDFURY_TEXT` |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 4 | 佣兵模式能力值变体（valueId 122-125） |
| SUBSET_RULE | 9 | 卡牌子集筛选规则 |
