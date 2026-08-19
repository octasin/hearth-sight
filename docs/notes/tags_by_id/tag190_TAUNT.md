# TAUNT (190)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag, SetTag], 5 files, 5 call sites
> `_query_dbf_tag.py` → 1927 records (CARD_TAG 1912 + KEYWORD_TEXT 1 + SUBSET_RULE 14) | `_query_card_tag.py` → 1912 cards

## 机制

TAUNT 是随从的关键词 tag——具有嘲讽的随从必须被对手优先攻击，相当于保护己方英雄和其他随从的"盾牌"。

客户端消费场景：
1. `EntityBase.HasTaunt()` 封装方法
2. TutorialKeywordManager 在教程模式中显示嘲讽关键词面板
3. RewindGameSpellController 将其列入状态回滚优先级列表
4. BattlegroundsZilliaxCardTextBuilder 映射酒馆战棋奇利亚斯模块 ID 107909 到 TAUNT
5. TeammateViewer 强制将队友实体的 TAUNT 设为 0（避免误导 UI 显示）

值完全由服务端控制。客户端唯一的 SetTag 在 TeammateViewer 中——但这只是为队友观察视角清零，不影响实际游戏逻辑。

### 值的来源

dbf 静态数据：1912 张卡牌在 CARD_TAG 中预设有 TAUNT=1。KEYWORD_TEXT 提供本地化文本。14 条 SUBSET_RULE 记录用于卡牌子集筛选。

### 生命周期

- **写入**：服务端通过 battlecry/spell 赋予或从 dbf 加载
- **读取**：EntityBase 查询、Actor 视觉更新、教程面板、Rewind 回滚
- **变化**：对局中可被赋予（buff）或被移除（沉默）
- **持久性**：持续到被移除、沉默或离开战场

## 代码引用

### EntityBase.cs — `HasTaunt()`（行：338-341）

```csharp
public bool HasTaunt()
{
    return this.HasTag(GAME_TAG.TAUNT);
}
```

简洁的封装方法供各系统查询。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：185-207）

```csharp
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
```

TAUNT 在 Rewind 优先级列表中位于 DIVINE_SHIELD 之后、REBORN 之前。

### TeammateViewer.cs — `SetTagsForTeammateEntity()`（行：364-376）

```csharp
entity.SetTag(GAME_TAG.ENTITY_ID, entityData.EntityID);
entity.SetTag<TAG_ZONE>(GAME_TAG.ZONE, zone);
entity.SetTag(GAME_TAG.CONTROLLER, entityData.Friendly ? GameState.Get().GetFriendlyPlayerId() : GameState.Get().GetOpposingPlayerId());
entity.SetTag<bool>(GAME_TAG.SUPPRES_ALL_SOUNDS_FOR_ENTITY, true);
entity.SetTag(GAME_TAG.CARDTYPE, entityData.Type);
entity.SetTag(GAME_TAG.TAUNT, 0);
```

双打模式中设置队友实体数据时，强制 TAUNT = 0——避免队友观察视角中错误显示嘲讽视觉效果（嘲讽只对敌方生效，队友视角不需要）。

### BattlegroundsZilliaxCardTextBuilder.cs — 奇利亚斯模块映射（行：113-118）

```csharp
{
    107909,
    GAME_TAG.TAUNT
},
{
    107910,
    GAME_TAG.REBORN
},
```

酒馆战棋奇利亚斯模块 ID 107909 映射到 TAUNT 关键词。

### TutorialKeywordManager.cs — 教程关键词面板（行：107-122）

与 WINDFURY 等 14 个关键词一同在 `SetupKeywordPanelIfNecessary()` 列表中——教程中为有 TAUNT 的实体设置嘲讽提示面板。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DIVINE_SHIELD | 194 | 同 Rewind 优先列表中的防御性关键词 |
| STEALTH | 191 | 同教程关键词列表；具有潜行的随从不能成为攻击目标，但嘲讽在此失效 |
| REBORN | 1085 | Rewind 列表中 TAUNT 之后的相邻关键词 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 无嘲讽 |
| 1 | 具有嘲讽——敌方必须优先攻击此随从 |
