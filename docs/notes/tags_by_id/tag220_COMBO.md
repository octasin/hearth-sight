# COMBO (220)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: [HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 178 records: CARD_TAG.json(174), KEYWORD_TEXT.json(1), SUBSET_RULE.json(3) | `_query_card_tag.py` → 174 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

COMBO 是一个关键词 tag，标记卡牌具有"连击"效果——如果本回合已经使用过其他卡牌，连击卡牌将触发额外的强化效果。这是潜行者职业的标志性关键词。

客户端消费场景：
1. `EntityBase.HasCombo()` 封装方法——供各系统判断实体是否有连击
2. Card 在更新 Actor 视觉状态时，检查 COMBO 且连击激活时设置 `CARD_COMBO` 状态（显示连击黄光效果）
3. TutorialKeywordManager 在教程模式下为连击卡牌设置关键词面板

值完全由服务端控制——客户端只调用 HasTag 读取，无 SetTag 写入。连击是否激活由 `Player.IsRealTimeComboActive()` 判断（服务端推送的运行时状态），与卡牌上的 COMBO tag 无关。

### 值的来源

dbf 静态数据：174 张卡牌在 CARD_TAG 中预设有 COMBO=1（52 条 isReferenceTag，137 条 isPowerKeywordTag）。KEYWORD_TEXT 提供本地化文本（`GLOBAL_KEYWORD_COMBO`）。3 条 SUBSET_RULE 用于卡牌子集筛选。

### 生命周期

- **写入**：服务端从 dbf 加载；卡牌出生时即带有 COMBO tag
- **读取**：EntityBase 查询、Card 视觉状态更新、教程面板
- **变化**：对局中一般不变（关键词是卡牌的固有文本属性）
- **持久性**：卡牌生命周期内不变

## 代码引用

### EntityBase.cs — `HasCombo()`（行：941-944）
```csharp
public bool HasCombo()
{
    return this.HasTag(GAME_TAG.COMBO);
}
```
简洁的封装方法。与 `HasDeathrattle()` 相邻定义。

### Card.cs — 手牌连击发光状态（行：5436-5443）
```csharp
bool flag3 = this.m_entity.GetZone() == TAG_ZONE.PLAY || (this.m_latestZoneChange != null && this.m_latestZoneChange.GetDestinationZone() != null && this.m_latestZoneChange.GetDestinationZone().m_ServerTag == TAG_ZONE.PLAY);
bool flag4 = !flag3 && this.m_entity.GetZone() == TAG_ZONE.HAND;
bool flag5 = this.m_entity.GetController().IsRealTimeComboActive();
if ((flag4 || this.m_entity.IsCardButton()) && flag5 && this.m_entity.HasTag(GAME_TAG.COMBO))
{
    this.m_actor.SetActorState(ActorStateType.CARD_COMBO);
    return true;
}
```
Card 状态更新函数中，判断手牌的连击视觉效果。三个条件依次检查：(1) 实体在手牌中（`flag4`：不在 PLAY 区且在 HAND 区）或为按钮，(2) 连击已激活（`flag5` = `IsRealTimeComboActive()`），(3) 卡牌自身有 COMBO tag。三者全满足时设置 `CARD_COMBO` yellow-glow 发光状态。此判断位于 PRINCESS（204）目标指示符处理后、POWERED_UP 状态之前。

### TutorialKeywordManager.cs — 教程关键词面板（行：106-122）
```csharp
private void SetUpPanels(EntityBase entityInfo)
{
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
}
```
14 个核心关键词按序注册到教程面板：TAUNT → STEALTH → DIVINE_SHIELD → SPELLPOWER → ENRAGED → CHARGE → BATTLECRY → FROZEN → FREEZE → WINDFURY → SECRET → DEATHRATTLE → OVERLOAD → COMBO。

### GAME_TAG.cs — 枚举定义（行：1101）
```csharp
COMBO = 220,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COMBO_ACTIVE | 266 | COMBO 视觉效果的前置条件——只有 COMBO_ACTIVE 为 true（本回合已使用过其他卡牌）时，COMBO 卡牌才显示黄色发光状态。`Card.cs` 中 `flag5` 来源即 `Player.IsRealTimeComboActive()`，`Player.OnRealTimeTagChanged()` 响应服务端下发的 COMBO_ACTIVE 变更 |
| OVERLOAD | 215 | 教程面板 `SetUpPanels` 中 COMBO 紧邻前一个注册的关键词 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 无连击 |
| 1 | 具有连击——本回合已使用其他卡牌时触发额外效果 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 174 | 174 张卡牌挂 COMBO=1（52 条 isReferenceTag，137 条 isPowerKeywordTag）|
| KEYWORD_TEXT | 1 | 关键词本地化文本（`GLOBAL_KEYWORD_COMBO`） |
| SUBSET_RULE | 3 | 卡牌子集筛选规则 |
