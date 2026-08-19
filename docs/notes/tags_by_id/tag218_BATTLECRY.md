# BATTLECRY (218)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 7 files, 8 call sites
> `_query_dbf_tag.py` → 3529 records (CARD_TAG 3520 + KEYWORD_TEXT 1 + SUBSET_RULE 8) | `_query_card_tag.py` → 3520 cards
> 🔵 客户端可验证

## 机制

BATTLECRY 是一个关键词 tag，标记卡牌具有战吼效果——当卡牌从手牌打出时立即触发的特殊能力。这是炉石最常用的关键词之一（3520 张卡牌持有），也是布尔 tag（有/无）。

客户端消费场景：
1. `EntityBase.HasBattlecry()` 封装方法——供各系统判断实体是否有战吼
2. InputManager 在战吼取消时区分提示文本——有战吼的卡牌取消时显示 "GAMEPLAY_MOBILE_BATTLECRY_CANCELED"，否则显示通用取消提示
3. RewindGameSpellController 将其列入 tag 优先级恢复列表
4. TutorialKeywordManager 在教程模式下设置战吼关键词面板
5. 三个冒险 Boss（GIL_Dungeon_Boss_47h、LOOT_Dungeon_BOSS_17h、LOOT_Dungeon_BOSS_38h）在玩家打出战吼随从时播放特殊台词

值完全由服务端控制——客户端只调用 HasTag 读取，无 SetTag 写入。

### 值的来源

dbf 静态数据：3520 张卡牌在 CARD_TAG 中预设有 BATTLECRY=1（353 条 isReferenceTag，3272 条 isPowerKeywordTag）。KEYWORD_TEXT 提供本地化文本（`GLOBAL_KEYWORD_BATTLECRY`）。8 条 SUBSET_RULE 用于卡牌子集筛选。

### 生命周期

- **写入**：服务端在卡牌出生时从 dbf 加载；部分效果可动态赋予战吼
- **读取**：EntityBase 查询、InputManager 取消提示、Rewind 回滚恢复、冒险台词触发、教程面板
- **变化**：对局中一般不变；可被效果赋予/移除（较少见）
- **持久性**：卡牌生命周期内通常不变

## 代码引用

### EntityBase.cs — `HasBattlecry()`（行：194-197）
```csharp
public bool HasBattlecry()
{
    return this.HasTag(GAME_TAG.BATTLECRY);
}
```
简洁的封装方法。与 `HasCharge()` 相邻定义——两者都是从手牌打出时的即时触发效果。

### InputManager.cs — 战吼取消提示（行：3649-3659）
```csharp
if (this.m_universalInputManager.IsTouchMode())
{
    string message;
    if (this.m_battlecrySourceCard.GetEntity().HasTag(GAME_TAG.BATTLECRY))
    {
        message = GameStrings.Get("GAMEPLAY_MOBILE_BATTLECRY_CANCELED");
    }
    else
    {
        message = GameStrings.Get("GAMEPLAY_MOBILE_TARGETING_CANCELED");
    }
}
```
触屏模式下，取消战吼目标选择时显示不同的提示文本——有战吼的卡牌显示"战吼已取消"，无战吼的显示通用"目标选择已取消"。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：185-214）
```csharp
GAME_TAG.POISONOUS,
GAME_TAG.BATTLECRY,
GAME_TAG.SPELLPOWER,
GAME_TAG.RUSH,
GAME_TAG.WINDFURY,
GAME_TAG.ELUSIVE,
```
BATTLECRY 在 Rewind 优先级列表中排第 15 位——在 POISONOUS 之后、SPELLPOWER 之前。

### TutorialKeywordManager.cs — `SetUpPanels()`（行：106-122）
```csharp
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.BATTLECRY);
```
BATTLECRY 在 14 个核心教程关键词列表中，位于 CHARGE 之后、FROZEN 之前。

### GIL_Dungeon_Boss_47h.cs — Boss 对战吼的回应（行：68-75, 104-110）
```csharp
// RespondToPlayedCard: 行 68
if (entity.HasTag(GAME_TAG.BATTLECRY))
{
    string text = base.PopRandomLineWithChance(this.m_RandomLines);
    if (text != null)
    {
        yield return base.PlayLineOnlyOnce(actor, text, 2.5f);
    }
}

// RespondToFriendlyPlayedCardWithTiming: 行 104
if (entity.HasTag(GAME_TAG.BATTLECRY))
{
    string text = base.PopRandomLineWithChance(this.m_RandomLines);
    if (text != null)
    {
        yield return base.PlayLineOnlyOnce(actor, text, 2.5f);
    }
}
```
女巫森林 47h 号 Boss 在两处监听玩家打出战吼随从——一处是敌方打出（`RespondToPlayedCard`），一处是友方打出（`RespondToFriendlyPlayedCardWithTiming`），从随机台词池中播放语音。

### LOOT_Dungeon_BOSS_17h.cs — Boss 对战吼的回应（行：93-100）
```csharp
if (entity.HasTag(GAME_TAG.BATTLECRY) && this.m_BattlecryLines.Count != 0)
{
    string randomLine = this.m_BattlecryLines[UnityEngine.Random.Range(0, this.m_BattlecryLines.Count)];
    yield return base.PlayLineOnlyOnce(enemyActor, randomLine, 2.5f);
    this.m_BattlecryLines.Remove(randomLine);
}
```
狗头人 17h 号 Boss 有专门的战吼台词列表，随机播放并不重复。

### LOOT_Dungeon_BOSS_38h.cs — 战吼+亡语复合台词（行：98-104）
```csharp
if (entity.HasTag(GAME_TAG.BATTLECRY) && chanceVO >= randomNum && this.m_BattlecryLines.Count != 0)
{
    string randomLine = this.m_BattlecryLines[UnityEngine.Random.Range(0, this.m_BattlecryLines.Count)];
    yield return base.PlayLineOnlyOnce(enemyActor, randomLine, 2.5f);
    this.m_BattlecryLines.Remove(randomLine);
}
```
狗头人 38h 号 Boss 在打出战吼或亡语随从时（50% 概率触发），分别从各自的台词池中播放语音。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COMBO | 220 | 连击——与战吼相似（从手牌打出时触发），`HasCombo()` 与 `HasBattlecry()` 相邻定义于 EntityBase |
| CHARGE | 197 | 冲锋——`HasCharge()` 与 `HasBattlecry()` 相邻定义于 EntityBase |
| DEATHRATTLE | 217 | 教程面板中相邻的关键词；LOOT_Dungeon_BOSS_38h 同时检查战吼和亡语 |
| SPELLPOWER | 192 | Rewind 列表中战吼之后相邻的关键词 |
| RUSH | 791 | Rewind 列表中相邻的关键词 |
| WINDFURY | 189 | Rewind 列表中相邻的关键词 |
| ELUSIVE | 1211 | Rewind 列表中相邻的关键词 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 无战吼 |
| 1 | 具有战吼——从手牌打出时触发效果 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 3520 | 3520 张卡牌挂 BATTLECRY=1（353 条 isReferenceTag，3272 条 isPowerKeywordTag）|
| KEYWORD_TEXT | 1 | 关键词本地化文本（`GLOBAL_KEYWORD_BATTLECRY`） |
| SUBSET_RULE | 8 | 卡牌子集筛选规则 |
