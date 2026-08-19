# IMMUNE (240)

> **Tier 1** 🔵 | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 6 files, 9 call sites
> `_query_dbf_tag.py` → 229 条记录 (CARD_TAG 220 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 8) | `_query_card_tag.py` → 220 cards

## 机制

IMMUNE（免疫）是最强大的防护类 tag 之一。携带此 tag 的实体同时免疫伤害、免疫治疗、且不能被选为敌方效果的目标。与 UNTOUCHABLE (448) 有重叠——EntityBase.IsImmune() 方法将两者同等对待。

在 Card.cs 中，`ShouldShowImmuneVisuals()` 方法通过检查 `HasTag(GAME_TAG.IMMUNE)` 且没有 `DONT_SHOW_IMMUNE` 来决定是否显示免疫视觉特效。这说明 IMMUNE 在客户端有可见的 UI 反馈（通常为金色护盾特效）。

dbf 数据方面：220 张卡牌在 CARD_TAG 中静态携带此 tag，值均为 1，其中 212 条为 isReferenceTag（引用 tag）。KEYWORD_TEXT 中对应关键词 `GLOBAL_KEYWORD_IMMUNE`，tooltip 顺序为 64000。另有 8 条来自 MODIFIED_LETTUCE_ABILITY_CARD_TAG（佣兵模式技能数据）。

### 值的来源

值由服务端通过 Power 脚本或 Aura 效果动态设置。dbf 中 220 张卡牌静态携带 IMMUNE = 1（几乎全部为引用 tag），说明多数卡牌是通过其他 tag 引用而非直接定义免疫效果。少数卡牌（如 cardId 42333, 45235, 46012, 46013, 56903, 56235, 91698, 73324）直接设置了此 tag。

### 生命周期

客户端通过 `HasTag` 在以下场景读取：
- **视觉渲染**：Card.ShouldShowImmuneVisuals() 和 ZonePlay 中的免疫特效展示/隐藏
- **状态更新**：Entity 的 `OnTagChanged` 和 `SetTags` 方法在 tag 变化时调用 `SetRealTimeIsImmune()` 更新实体的实时免疫状态
- **多用途检查**：Actor.cs 检查多种 tag（免疫、激怒、圣盾、冻结等）用于视觉状态判断
- **回退游戏**：RewindGameSpellController 在优先 tag 列表中将 IMMUNE 列入需要回溯的状态
写入由服务端 Power 脚本或 Aura 控制。

## 代码引用

### EntityBase.cs — `IsImmune()`（行：266-268）
```csharp
public bool IsImmune()
{
    return this.HasTag(GAME_TAG.IMMUNE) || this.HasTag(GAME_TAG.UNTOUCHABLE);
}
```
全局免疫判断——IMMUNE 和 UNTOUCHABLE (448) 被视为同等级别的免疫状态。

### Card.cs — `ShouldShowImmuneVisuals()`（行：3747-3749）
```csharp
public bool ShouldShowImmuneVisuals()
{
    return this.m_entity != null && this.m_entity.HasTag(GAME_TAG.IMMUNE) && !this.m_entity.HasTag(GAME_TAG.DONT_SHOW_IMMUNE);
}
```
控制免疫视觉特效——需要同时满足有 IMMUNE tag 且无 DONT_SHOW_IMMUNE tag。

### Entity.cs — `OnTagChanged` 中的 tag 处理（行：180-193）
```csharp
else if (tag <= GAME_TAG.IMMUNE)
{
    if (tag == GAME_TAG.CARDTYPE)
    {
        this.SetRealTimeCardType((TAG_CARDTYPE)change.Value);
        return;
    }
    if (tag != GAME_TAG.IMMUNE)
    {
        return;
    }
    this.SetRealTimeIsImmune(change.Value);
    return;
}
```
tag 变更时调用 `SetRealTimeIsImmune()` 更新客户端实体的实时免疫状态。

### Entity.cs — `SetTags` 中批量设置 tag（行：2874-2878）
```csharp
if (name == GAME_TAG.IMMUNE)
{
    this.SetRealTimeIsImmune(tag.Value);
    continue;
}
```
在批量设置全部 tag 时遍历处理，遇到 IMMUNE 时同步更新实时状态。

### Actor.cs — 多 tag 视觉状态检查（行：1661-1670）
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
```
Actor 外观系统检查多种状态 tag 以确定实体显示何种视觉特效。IMMUNE 是其中之一。

### ZonePlay.cs — 火焰法术免疫特效激活（行：92-100）
```csharp
for (int i = 0; i < this.m_cards.Count; i++)
{
    Card card = this.m_cards[i];
    Entity entity2 = card.GetEntity();
    if (entity2.HasTag(GAME_TAG.IMMUNE_TO_FIRE_SPELLS) && !entity2.HasTag(GAME_TAG.IMMUNE))
    {
        card.GetActor().ActivateSpellBirthState(SpellType.IMMUNE);
    }
}
```
对火焰法术免疫的随从，在已免疫时不再额外播放免疫特效（避免重复视觉效果）。

### ZonePlay.cs — 火焰法术免疫特效取消（行：117-125）
```csharp
for (int i = 0; i < this.m_cards.Count; i++)
{
    Card card = this.m_cards[i];
    Entity entity2 = card.GetEntity();
    if (entity2.HasTag(GAME_TAG.IMMUNE_TO_FIRE_SPELLS) && !entity2.HasTag(GAME_TAG.IMMUNE))
    {
        card.GetActor().ActivateSpellDeathState(SpellType.IMMUNE);
    }
}
```
火焰法术离开时取消免疫特效，同样仅在实体本身不免疫时才执行。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：187-204）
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
    // ... 后续还有 RUSH, WINDFURY, ELUSIVE 等 16 项
```
IMMUNE 被列入需要优先恢复/回溯的 tag 列表，在 Rewind 机制中作为需要回溯的关键状态之一。

### GAME_TAG.cs — 枚举定义（行：915）
```csharp
IMMUNE = 240,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 220 | 全部值为 1，布尔型标记；212 条 isReferenceTag=1（引用 tag 占 96%） |
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_IMMUNE`，文本键 `GLOBAL_KEYWORD_IMMUNE_TEXT`，tooltip 顺序 64000 |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 8 | 佣兵模式技能数据，值均为 1，均为引用 tag |

**值分布**：`{1: 220}` — 仅布尔型标记，值为 1 表示"免疫"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| UNTOUCHABLE | 448 | 在 `EntityBase.IsImmune()` 中同等级别——两者之一为真即视为免疫 |
| CANT_BE_HEALED | 239 | 免疫的子集——IMMUNE 同时阻止伤害和治疗，CANT_BE_HEALED 仅限制治疗 |
| IMMUNE_TO_FIRE_SPELLS | 4066 | 特定派系的免疫——对火焰法术的免疫，在 ZonePlay 中与 IMMUNE 联动检查避免重复特效 |

DONT_SHOW_IMMUNE（auto-increment ID，GAME_TAG.cs 中无显式赋值）在 Card.ShouldShowImmuneVisuals() 中出现，用于抑制免疫视觉特效。

## 值语义

**类型**：布尔（所有 dbf 记录值为 1）

| 值 | 含义 |
|----|------|
| 0 | 不免疫 |
| 1 | 免疫（免疫伤害、免疫治疗、不可被敌方效果选为目标） |
