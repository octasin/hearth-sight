# ELUSIVE (1211)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 102 records (CARD_TAG 100 + KEYWORD_TEXT 1 + SUBSET_RULE 1) | `_query_card_tag.py` → 100 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

ELUSIVE（"无法成为法术或英雄技能的目标"）是炉石的常驻关键词能力。具有 ELUSIVE 的随从不能被法术（spell）或英雄技能（hero power）选为目标。这是类似 STEALTH 的防御性关键词，但只针对法术/技能目标选择，不影响随从攻击目标。目标合法性判断逻辑在服务端执行，客户端代码中未暴露。

### 值的来源

主要来自 dbf 静态配置（CARD_TAG 中 100 张卡牌，全部 value=1）。其中 72 条为 isPowerKeywordTag（卡牌自身关键词），33 条为 isReferenceTag（通过关联引用获得）。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_ELUSIVE`。SUBSET_RULE 中有一条规则（subsetId 1453），按 tagId=1211 且值为 0 的条件筛选排除 ELUSIVE 卡牌。运行时也可通过效果/aura 动态赋予。

### 生命周期

卡牌设计时在 CARD_TAG 中静态配置。对局中加载到实体 tag 表。服务端使用此 tag 在目标选择时检查是否允许被法术/英雄技能选中。客户端在英雄钻石卡视觉特效检查和游戏回放优先 tag 列表中读取此 tag。

## 代码引用

### Actor.cs — `IsEntityStateBadForHeroDiamondVisuals()`（行：1665）

```csharp
bool flag = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag2 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
bool flag3 = this.m_entity.HasTag(GAME_TAG.HEAVILY_ARMORED);
bool flag4 = this.m_entity.HasTag(GAME_TAG.IMMUNE);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ELUSIVE);
bool flag6 = this.m_entity.HasTag(GAME_TAG.DIVINE_SHIELD);
bool flag7 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag8 = this.m_entity.HasTag(GAME_TAG.FROZEN);
bool flag9 = this.m_entity.HasTag(GAME_TAG.SHADOWFORM);
bool flag10 = this.m_entity.HasTag(GAME_TAG.DORMANT);
global::Card card = this.GetCard();
if (card != null)
{
    Spell actorSpell = card.GetActorSpell(SpellType.DORMANT, false);
    if (actorSpell != null && actorSpell.GetActiveState() != SpellStateType.NONE)
    {
        flag10 = true;
    }
}
bool flag11 = false;
if (this.m_card != null && this.m_card.GetZone() is ZoneGraveyard)
{
    flag11 = true;
}
return flag || flag2 || flag3 || flag4 || flag5 || flag6 || flag7 || flag8 || flag9 || flag10 || flag11;
```

在英雄钻石卡视觉特效状态检查中，ELUSIVE 与 10 个其他实体状态 tag 并列——任何一项为真则跳过英雄钻石卡特效。这是一个纯视觉层面的检查。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：207）

```csharp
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
    GAME_TAG.ELITE,
    GAME_TAG.STEALTH,
    ...
};
```

ELUSIVE 被列入游戏回放（Rewind）系统的优先 tag 跟踪列表，与 CANT_BE_TARGETED_BY_HERO_POWERS、STEALTH 等防御性关键词同处一个列表。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_BE_TARGETED_BY_HERO_POWERS | 332 | 功能相似——均阻止被英雄技能选中；RewindGameSpellController 同列表中相邻 |
| STEALTH | 191 | 功能相似——防御性关键词，阻止被攻击或法术选中；同列表、同视觉检查 |
| ENRAGED | 212 | Actor.cs IsEntityStateBadForHeroDiamondVisuals 中同组检查的视觉状态 tag |
| IS_VAMPIRE | 680 | Actor.cs 中同组检查的视觉状态 tag |
| HEAVILY_ARMORED | 421 | Actor.cs 中同组检查的视觉状态 tag |
| IMMUNE | 240 | Actor.cs 中同组检查的视觉状态 tag；RewindGameSpellController 同列表 |
| DIVINE_SHIELD | 194 | Actor.cs 中同组检查的视觉状态 tag；RewindGameSpellController 同列表 |
| FROZEN | 260 | Actor.cs 中同组检查的视觉状态 tag |
| SHADOWFORM | 416 | Actor.cs 中同组检查的视觉状态 tag |
| DORMANT | 1518 | Actor.cs 中同组检查的视觉状态 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无 ELUSIVE——可正常被法术和英雄技能选中 |
| 1 | 具有 ELUSIVE——不能被法术或英雄技能选为目标 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 100 | 全部 value=1（布尔型关键词）；72 条 isPowerKeywordTag，33 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_ELUSIVE`，本地化文本键 `GLOBAL_KEYWORD_ELUSIVE_TEXT`、参考文本键 `GLOBAL_KEYWORD_ELUSIVE_REF_TEXT` |
| SUBSET_RULE | 1 | subsetId 1453，规则类型 1，按 tagId=1211 min=0 max=0 筛选（排除 ELUSIVE 卡牌） |
