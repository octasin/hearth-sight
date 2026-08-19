# SECRET (219)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 5 files, 5 call sites
> `_query_dbf_tag.py` → 312 records (CARD_TAG 305 + KEYWORD_TEXT 1 + SUBSET_RULE 6) | `_query_card_tag.py` → 305 cards
> 🔵 客户端可验证

## 机制

SECRET 是一个关键词 tag，标记卡牌为"奥秘"——奥秘是一类特殊的法术卡牌，使用后不立即生效，而是以隐藏状态挂在英雄头像上，当满足特定条件时自动触发。

客户端消费场景：
1. `EntityBase.IsSecret()` 封装方法——判断实体是否为奥秘（额外排除 BACON_SPELL）
2. `Player.TotalSpellpower()` 中——奥秘和 SIGIL 不受法术强度加成（num 设为 0）
3. `Card.IsSpellWithSpellPower()` 中——有 SECRET 或 SIGIL 的法术不能从临时法术强度受益
4. `TooltipPanelManager` 在 tooltip 面板中有专门的 SECRET 处理逻辑——仅在实体不在 SECRET 区域或不满足 `IsSecret()` 时才显示 tooltip
5. `TutorialKeywordManager` 在教程模式下为奥秘卡牌设置关键词提示面板

值完全由服务端控制——客户端只调用 HasTag 读取，无 SetTag 写入。

### 值的来源

dbf 静态数据：305 张卡牌在 CARD_TAG 中预设有 SECRET=1（155 条 isReferenceTag，166 条 isPowerKeywordTag）。KEYWORD_TEXT 提供本地化文本（`GLOBAL_KEYWORD_SECRET`）。6 条 SUBSET_RULE 用于卡牌子集筛选。

### 生命周期

- **写入**：服务端从 dbf 加载；奥秘卡牌出生时即带有 SECRET tag
- **读取**：EntityBase 判断、法术强度计算、Tooltip 面板、教程面板、Card 视觉状态
- **变化**：对局中一般不变（奥秘被触发后实体消失，而非 SECRET tag 被移除）
- **持久性**：奥秘实体生命周期内不变

## 代码引用

### EntityBase.cs — `IsSecret()`（行：592-595）
```csharp
public bool IsSecret()
{
    return this.HasTag(GAME_TAG.SECRET) && !this.IsBaconSpell();
}
```
封装方法。额外检查 `IsBaconSpell()`——酒馆战棋法术不会被误判为奥秘。

### Player.cs — `TotalSpellpower()`（行：218-225）
```csharp
public int TotalSpellpower(Entity ent, TAG_SPELL_SCHOOL spellSchool = TAG_SPELL_SCHOOL.NONE)
{
    int num = 1;
    if (ent.HasTag(GAME_TAG.SECRET) || ent.HasTag(GAME_TAG.SIGIL))
    {
        num = 0;
    }
```
奥秘和 SIGIL（印记）法术不受法术强度加成。`num = 0` 使得后续法强累加无效。

### Card.cs — `IsSpellWithSpellPower()`（行：1324）
```csharp
return controller.TotalSpellpower(this.m_entity, spellSchool2) != 0
    && ((!this.m_entity.HasTag(GAME_TAG.SECRET) && !this.m_entity.HasTag(GAME_TAG.SIGIL))
    || !controller.IsSpellpowerTemporary(spellSchool2))
    && (spellSchool == TAG_SPELL_SCHOOL.NONE || spellSchool == spellSchool2)
    && (this.m_entity.IsAffectedBySpellPower() || ...);
```
判断法术是否受法强影响。SECRET 和 SIGIL 的法术仅在非临时法强（永久法强）时才能受益。

### TooltipPanelManager.cs — 奥秘 tooltip 处理（行：1421-1427）
```csharp
if (tag == GAME_TAG.SECRET)
{
    if (mainEntityBaseForKeyword.GetZone() != TAG_ZONE.SECRET || !mainEntityBaseForKeyword.IsSecret())
    {
        this.SetupKeywordPanelIfNecessary(entityInfo, tag);
    }
}
```
奥秘 tooltip 的显示逻辑：实体不在 SECRET 区域时正常显示关键词面板；在 SECRET 区域且 `IsSecret()` 返回 true 时不显示（已挂在英雄头像上的奥秘不需要 tooltip）。

### TutorialKeywordManager.cs — 教程关键词面板（行：106-122）
```csharp
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.SECRET);
```
SECRET 在 14 个核心教程关键词列表中，位于 WINDFURY 之后、DEATHRATTLE 之前。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SIGIL | 1749 | 印记——与 SECRET 在法术强度计算中并列检查，同样不受法强加成 |
| SECRET_DEATHRATTLE | 789 | 奥秘亡语——`HasSecretDeathrattle()` 与 `IsSecret()` 在 EntityBase 中相邻定义 |
| DEATHRATTLE | 217 | 教程面板中 SECRET 之后相邻的关键词 |
| WINDFURY | 189 | 教程面板中 SECRET 之前的关键词 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 非奥秘 |
| 1 | 奥秘——打出后隐藏于英雄头像，条件触发后自动生效 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 305 | 305 张卡牌挂 SECRET=1（155 条 isReferenceTag，166 条 isPowerKeywordTag）|
| KEYWORD_TEXT | 1 | 关键词本地化文本（`GLOBAL_KEYWORD_SECRET`） |
| SUBSET_RULE | 6 | 卡牌子集筛选规则 |
