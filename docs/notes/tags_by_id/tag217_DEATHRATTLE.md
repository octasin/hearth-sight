# DEATHRATTLE (217)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 6 files, 6 call sites
> `_query_dbf_tag.py` → 2044 records (CARD_TAG 2030 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 4 + SUBSET_RULE 9) | `_query_card_tag.py` → 2030 cards
> 🔵 客户端可验证

## 机制

DEATHRATTLE 是一个关键词 tag，标记卡牌具有亡语效果——当随从死亡时触发的特殊能力。这是布尔 tag（有/无），实际亡语效果由服务端 power 脚本定义。

客户端消费场景：
1. `EntityBase.HasDeathrattle()` 封装方法——供各系统判断实体是否有亡语
2. RewindGameSpellController 将其列入 tag 优先级恢复列表——时光倒流时需要恢复亡语状态
3. TutorialKeywordManager 在教程模式下为有亡语的卡牌设置关键词提示面板
4. 多个冒险 Boss（GIL_Dungeon_Boss_43h、LOOT_Dungeon_BOSS_16h、LOOT_Dungeon_BOSS_38h）在玩家打出亡语随从时播放特殊台词

值完全由服务端控制——客户端只调用 HasTag 读取，无 SetTag 写入。

### 值的来源

dbf 静态数据：2030 张卡牌在 CARD_TAG 中预设有 DEATHRATTLE=1（532 条 isReferenceTag）。KEYWORD_TEXT 提供本地化文本（`GLOBAL_KEYWORD_DEATHRATTLE`）。4 条 MODIFIED_LETTUCE_ABILITY_CARD_TAG 用于佣兵模式。9 条 SUBSET_RULE 用于卡牌子集筛选。

### 生命周期

- **写入**：服务端在随从出生时从 dbf 加载；部分效果可动态赋予亡语
- **读取**：EntityBase 查询、Rewind 回滚恢复、冒险台词触发、教程面板
- **变化**：可被沉默移除；可被效果赋予
- **持久性**：持续到随从死亡触发、被沉默移除或离开战场

## 代码引用

### EntityBase.cs — `HasDeathrattle()`（行：947-950）
```csharp
public bool HasDeathrattle()
{
    return this.HasTag(GAME_TAG.DEATHRATTLE);
}
```
简洁的封装方法。与 `IsSilenced()` 相邻定义——沉默与亡语互为对抗关系。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：185-214）
```csharp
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
```
DEATHRATTLE 在 Rewind 优先级列表中排第 11 位——在 REBORN 之后、LIFESTEAL 之前。时光倒流法术回滚状态时按此顺序恢复 tag。

### TutorialKeywordManager.cs — `SetUpPanels()`（行：106-122）
```csharp
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.DEATHRATTLE);
```
DEATHRATTLE 在 14 个核心教程关键词列表中，位于 SECRET 之后、OVERLOAD 之前。

### GIL_Dungeon_Boss_43h.cs — Boss 对亡语的回应（行：93-100）
```csharp
if (entity.HasTag(GAME_TAG.DEATHRATTLE))
{
    string text = base.PopRandomLineWithChance(this.m_RandomLines);
    if (text != null)
    {
        yield return base.PlayLineOnlyOnce(enemyActor, text, 2.5f);
    }
}
```
女巫森林 43h 号 Boss 在玩家打出亡语随从时从随机台词池中播放回应语音。

### LOOT_Dungeon_BOSS_16h.cs — Boss 对亡语的回应（行：84-91）
```csharp
if (entity.HasTag(GAME_TAG.DEATHRATTLE) && this.m_DeathrattleLines.Count != 0)
{
    string randomLine = this.m_DeathrattleLines[UnityEngine.Random.Range(0, this.m_DeathrattleLines.Count)];
    yield return base.PlayLineOnlyOnce(actor, randomLine, 2.5f);
    this.m_DeathrattleLines.Remove(randomLine);
}
```
狗头人地下城 16h 号 Boss 有专门的亡语台词列表，打出亡语随从时随机播放一句并从列表中移除（不重复）。

### LOOT_Dungeon_BOSS_38h.cs — 亡语+战吼复合台词（行：106-113）
```csharp
if (entity.HasTag(GAME_TAG.DEATHRATTLE) && chanceVO >= randomNum && this.m_DeathrattleLines.Count != 0)
{
    string randomLine = this.m_DeathrattleLines[UnityEngine.Random.Range(0, this.m_DeathrattleLines.Count)];
    yield return base.PlayLineOnlyOnce(enemyActor, randomLine, 2.5f);
    this.m_DeathrattleLines.Remove(randomLine);
}
```
狗头人 38h 号 Boss 在打出战吼或亡语随从时（50% 概率触发），分别从各自的台词池中播放语音。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SILENCED | 188 | 沉默是亡语的硬克制——`HasDeathrattle()` 与 `IsSilenced()` 在 EntityBase 中相邻定义；沉默后亡语不再触发 |
| REBORN | 1085 | 重生是亡语的变体——随从死亡后以 1 血复活；Rewind 列表中与 DEATHRATTLE 相邻 |
| BATTLECRY | 218 | Rewind 和教程面板中同列表的关键词；LOOT_Dungeon_BOSS_38h 同时检查两者 |
| LIFESTEAL | 685 | Rewind 列表中 DEATHRATTLE 之后相邻的关键词 |
| TRIGGER_VISUAL | 32 | Rewind 列表中相邻的视觉触发 tag |
| POISONOUS | 363 | Rewind 列表中相邻的关键词 |
| SECRET_DEATHRATTLE | 789 | 奥秘亡语——亡语的特殊形式 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 无亡语 |
| 1 | 具有亡语——随从死亡时触发效果 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2030 | 2030 张卡牌挂 DEATHRATTLE=1（532 条 isReferenceTag，1550 条 isPowerKeywordTag） |
| KEYWORD_TEXT | 1 | 关键词本地化文本（`GLOBAL_KEYWORD_DEATHRATTLE`） |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 4 | 佣兵模式能力值变体 |
| SUBSET_RULE | 9 | 卡牌子集筛选规则 |
