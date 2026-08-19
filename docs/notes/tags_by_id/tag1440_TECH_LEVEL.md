> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 5 files, 7 call sites
> `_query_dbf_tag.py` → 2621 records (CARD_TAG 2606 + SUBSET_RULE 15) | `_query_card_tag.py` → 2606 cards
> 🔵 客户端可验证

# TECH_LEVEL (1440)

## 机制

TECH_LEVEL 是一个数值型 tag，标记一张酒馆战棋随从卡牌的科技等级（也称"酒馆等级"或"星级"）。科技等级决定了该随从在酒馆中出现的最低酒馆等级要求——玩家必须先升级到对应酒馆等级，才能看到并招募该等级的随从。

这是酒馆战棋的核心标签之一，2600+ 张卡牌使用此 tag。客户端代码在以下场景消费：

1. **渲染判断**：Actor 检查实体是否有 TECH_LEVEL tag，用于判断是否为酒馆随从的特殊渲染逻辑（如法术与随从区分）。
2. **UI 展示**：Banner 在显示卡牌预览时检查 tech level 是否为 0，非零则显示科技等级法术效果（星级图标）。
3. **图鉴覆盖**：BattlegroundsGuidePuck 和 BattlegroundsMinionGalleryManager 在随从图鉴中，可以根据服务端下发的数据覆盖本地卡牌的 TECH_LEVEL 值（因为某些随从在不同赛季可能调整等级）。
4. **便利方法**：EntityBase.GetTechLevel() 封装了 GetTag(GAME_TAG.TECH_LEVEL)，供其余客户端逻辑使用。

### 值的来源

值主要来自 dbf 静态数据（CARD_TAG.json，2606 条记录，值范围为 1-7）。SUBSET_RULE 中有 15 条规则（m_minValue=1, m_maxValue=6），用于按科技等级筛选随从子集。

运行时，服务端可能通过 `BattlegroundsMinionGalleryManager` 的数据覆盖机制调整个别随从的科技等级（为图鉴和预览用途），但核心值来自 dbf。

### 生命周期

以 dbf 静态值为主——卡牌出厂时已设定科技等级。对局中，客户端的 `BattlegroundsMinionGalleryManager` 和 `BattlegroundsGuidePuck` 可能通过 SetTag 覆盖本地值（为 UI 显示用途），但这是客户端的临时展示覆盖，不影响对局实际逻辑。

## 代码引用

### EntityBase.cs — `GetTechLevel()`（行：979）
```csharp
public int GetTechLevel()
{
    return this.GetTag(GAME_TAG.TECH_LEVEL);
}
```
便捷方法，封装了 TECH_LEVEL tag 的 GetTag 读取。

### Actor.cs — 酒馆法术/随从判断（行：6637）
```csharp
bool flag2 = (this.m_entity != null && (this.m_entity.IsBaconSpell() || this.m_entity.IsSpell())) || (this.m_entityDef != null && (this.m_entityDef.IsBaconSpell() || this.m_entityDef.IsSpell()));
return ((this.m_entity != null && this.m_entity.HasTag(GAME_TAG.TECH_LEVEL)) || (this.m_entityDef != null && this.m_entityDef.HasTag(GAME_TAG.TECH_LEVEL))) && flag2;
```
Actor 在判断是否为酒馆法术的渲染逻辑中，检查实体是否有 TECH_LEVEL tag（酒馆随从特有）并结合法术类型判断。有 TECH_LEVEL 且是法术型 → 判定为酒馆法术 Actor。

### Banner.cs — 科技等级视觉效果（行：411）
```csharp
if (fullDef.EntityDef.GetTag(GAME_TAG.TECH_LEVEL) != 0)
{
    component.m_manaObject.SetActive(false);
    component.SetShowCostOverride(-1);
    Spell techLevelSpell = component.GetTechLevelSpell();
    if (techLevelSpell != null)
    {
        techLevelSpell.GetComponent<PlayMakerFSM>().FsmVariables.GetFsmInt("TechLevel").Value = component.GetEntityDef().GetTechLevel();
```
Banner 在展示卡牌全息预览时，如果卡牌的 TECH_LEVEL 非零，则隐藏法力消耗显示（`m_manaObject.SetActive(false)`），替代显示科技等级法术效果（星级图标）。法术的 FSM 变量 "TechLevel" 设置为实际的科技等级数值。

### BattlegroundsGuidePuck.cs — 悬停卡牌科技等级覆盖（行：135）
```csharp
if (BattlegroundsMinionGalleryManager.Get().GetServerMinionDataIfDifferent(cardDBID, out tagValue, out tagValue2, out tagValue3))
{
    EntityDef entityDef2 = entityDef.Clone();
    entityDef2.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, tagValue);
    entityDef2.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, tagValue2);
    entityDef2.SetTag(GAME_TAG.TECH_LEVEL, tagValue3);
    hoverCardActor.SetEntityDef(entityDef2);
}
```
酒馆随从图鉴界面中，当悬停显示一张卡牌时，如果服务端提供了与本地定义不同的数据，则克隆 EntityDef 并通过 SetTag 覆盖 TECH_LEVEL（以及 TAG_SCRIPT_DATA_NUM_1/2）为服务端最新值。

### BattlegroundsMinionGalleryManager.cs — 图鉴数据覆盖（行：983, 1029, 1041）
**行 983** — GameTagOverrides 设置：
```csharp
cardDataModel.GameTagOverrides.Add(new GameTagValueDataModel
{
    GameTag = GAME_TAG.TECH_LEVEL,
    Value = value3
});
```
在构建图鉴卡牌数据模型时，将服务端下发的科技等级值加入 tag 覆盖列表。

**行 1029** — 服务端数据缓存：
```csharp
this.m_serverMinionData[cardData.CardDBID] = new BattlegroundsMinionGalleryManager.ServerMinionData(cardData.Sdn1, cardData.Sdn2, entityDef.GetTag(GAME_TAG.TECH_LEVEL));
```
当服务端下发的 SDN 数据与本地不一致时，将本地的 TECH_LEVEL 值（GetTag）存入服务端数据缓存。

**行 1041** — 池数据校验：
```csharp
if (entityDef.GetTag(GAME_TAG.TECH_LEVEL) != poolData.Tier)
{
    this.SetServerMinionDataIfNecessary(poolData.CardDBID, poolData.Tier, entityDef);
```
当本地 EntityDef 的 TECH_LEVEL 与服务器池数据中的 Tier 不匹配时，触发数据同步更新。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_TECH_LEVEL | 1377 | 玩家的酒馆等级，决定能招募的随从 TECH_LEVEL 上限；两者不同——TECH_LEVEL 是随从标签，PLAYER_TECH_LEVEL 是玩家标签 |
| TECH_LEVEL_MANA_GEM | 1442 | 同名法力水晶样式 tag，用于科技等级对应的水晶外观 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 在 BattlegroundsGuidePuck 中与 TECH_LEVEL 一起被覆盖，同属服务端下发的随从数据 |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 同上，随从的脚本数据参数，与 TECH_LEVEL 并列覆盖 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无科技等级（非酒馆随从或未设定） |
| 1 | 1 星随从（348 张） |
| 2 | 2 星随从（297 张） |
| 3 | 3 星随从（560 张） |
| 4 | 4 星随从（465 张） |
| 5 | 5 星随从（606 张） |
| 6 | 6 星随从（272 张） |
| 7 | 7 星随从（58 张） |

值分布来自 `_query_card_tag.py` 的 distinctValues 和 `_query_dbf_tag.py` 的 value_distribution。

## dbf

CARD_TAG 中 2606 条记录，覆盖值域 1-7（以 5 星最多，7 星最少）。SUBSET_RULE 中 15 条规则（m_minValue=1, m_maxValue=6），用于按科技等级筛选随从子集池。
