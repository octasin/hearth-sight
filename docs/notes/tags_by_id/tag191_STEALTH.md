# STEALTH (191)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 8 files, 10 call sites
> `_query_dbf_tag.py` → 308 records (CARD_TAG 295 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 4 + SUBSET_RULE 8) | `_query_card_tag.py` → 295 cards

## 机制

STEALTH 是一个关键词 tag，赋予随从潜行能力——具有潜行的随从无法被敌方指定为攻击或法术目标（除非有特定卡牌效果破隐）。潜行在随从造成伤害后自动失效。

客户端消费场景：
1. `EntityBase.IsStealthed()` 和 `EntityBase.HasStealth()` 两个封装方法
2. Actor 视觉更新时检查 STEALTH 来决定卡牌边框和视觉效果
3. Card.OnTagChanged 中 STEALTH 变化触发视觉响应
4. TooltipPanelManager 在酒馆战棋模式中，STEALTH 指向特殊 tooltip (`BACON_STEALTH_TOOLTIP`)
5. TutorialKeywordManager 在教程模式中设置潜行关键词面板
6. RewindGameSpellController 将其列入优先恢复列表
7. BattlegroundsZilliaxCardTextBuilder 映射模块 ID 108931 到 STEALTH
8. GIL_Dungeon_Boss_52h 在冒险 Boss 对局中检测打出潜行随从来播放特殊台词

值由服务端控制。客户端只读不写。

### 值的来源

dbf 静态数据：295 张卡牌在 CARD_TAG 中预设有 STEALTH=1。KEYWORD_TEXT 提供本地化文本。4 条 MODIFIED_LETTUCE_ABILITY_CARD_TAG 用于佣兵模式。

### 生命周期

- **写入**：服务端从 dbf 加载或通过效果赋予
- **读取**：Actor 视觉、EntityBase 查询（两处封装）、工具提示、教程面板
- **变化**：随从造成伤害后自动失去潜行；可被效果移除
- **持久性**：持续到造成伤害、被移除或离开战场

## 代码引用

### EntityBase.cs — `IsStealthed()` / `HasStealth()`（行：332-335 / 935-938）

```csharp
public bool IsStealthed()
{
    return this.HasTag(GAME_TAG.STEALTH);
}

public bool HasStealth()
{
    return this.GetTag(GAME_TAG.STEALTH) > 0;
}
```

两个封装方法：`IsStealthed()` 用 HasTag（纯布尔判断），`HasStealth()` 用 GetTag > 0（数值判断）。两者语义等价——CARD_TAG 数据中 STEALTH 值始终为 1。

### Actor.cs — 潜行视觉状态（行：1621-1634）

```csharp
bool flag3 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag4 = this.m_entity.HasTag(GAME_TAG.DORMANT);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag6 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
// ...
bool flag7 = this.m_entity.HasTag(GAME_TAG.STEALTH);
```

Actor 在两处独立的视觉状态判断方法中检查 STEALTH——潜行状态影响卡牌边框着色、高亮效果等。

### Card.cs — `OnTagChanged()` STEALTH 分支（行：3038-3044）

```csharp
if (tag <= GAME_TAG.CLASS)
{
    if (tag != GAME_TAG.STEALTH)
    {
        if (tag != GAME_TAG.CLASS)
        {
            goto IL_A24;
```

Card.OnTagChanged 的超长 switch 中，STEALTH 的变化会触发卡牌 Actor 的视觉更新——类似 EXHAUSTED、TRIGGER_VISUAL 的处理模式。

### GIL_Dungeon_Boss_52h.cs — 冒险 Boss 回应台词（行：159-163）

```csharp
if (entity.HasTag(GAME_TAG.STEALTH))
{
    string text = base.PopRandomLineWithChance(this.m_RandomStealthLines);
    if (text != null)
    {
```

女巫森林冒险中，Boss 52h（GIL_Dungeon_Boss_52h）在玩家打出具有 STEALTH 的随从时，从随机台词池中播放特殊回应语音。

### TooltipPanelManager.cs — 酒馆战棋模式（行：1952-1955）

```csharp
if (tag == GAME_TAG.STEALTH)
{
    this.SetupKeywordPanel(GAME_TAG.BACON_STEALTH_TOOLTIP);
    return true;
}
```

酒馆战棋模式中，STEALTH 的 tooltip 被重定向到 `BACON_STEALTH_TOOLTIP`——使用酒馆战棋专属的提示文本。

### BattlegroundsZilliaxCardTextBuilder.cs — 奇利亚斯模块（行：127-130）

```csharp
{
    108931,
    GAME_TAG.STEALTH
},
```

酒馆战棋奇利亚斯模块 ID 108931 映射到 STEALTH 关键词。

### RewindGameSpellController.cs — 优先恢复列表

STEALTH 在 Rewind 优先级列表中位于所有核心关键词之后（在 CANT_BE_TARGETED_BY_HERO_POWERS 附近）——作为次要关键词，优先级低于 ZONE/DAMAGE/HEALTH 等基础状态。

### TutorialKeywordManager.cs — 教程关键词面板

与 TAUNT、DIVINE_SHIELD 等核心关键词一同在教程面板设置列表中。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAUNT | 190 | 同教程面板和 Rewind 列表；潜行+嘲讽相互作用——潜行随从有嘲讽时敌方是否能攻击取决于是否有其他嘲讽目标 |
| DIVINE_SHIELD | 194 | 同 Actor 视觉状态判断中相邻检查的关键词 |
| DORMANT | 1518 | Actor 中与 STEALTH 并列检查的休眠状态 |
| BACON_STEALTH_TOOLTIP | 2704 | 酒馆战棋专属潜行 tooltip tag；TooltipPanelManager 中 STEALTH 被重定向至此 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 无潜行 |
| 1 | 潜行——无法被敌方指定为目标；造成伤害后自动失去 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 295 | 295 张卡牌挂 STEALTH=1 |
| KEYWORD_TEXT | 1 | 本地化关键词文本 |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 4 | 佣兵模式能力值变体 |
| SUBSET_RULE | 8 | 卡牌子集筛选规则 |
