# COLOSSAL (2247)

## 机制

巨型关键字 tag——标记随从拥有"巨型"效果：打出时召唤关联的肢体随从。是炉石的可收集卡牌关键字之一。

巨型随从由主体 + 多个肢体组成。身体部件的关系通过以下 tag 标记：
- **COLOSSAL (2247)**：标记实体为巨型随从主体
- **COLOSSAL_LIMB (2248)**：标记实体为巨型随从的肢体（sequential = 2248，即跟随 COLOSSAL）
- **COLOSSAL_LIMB_ON_LEFT (2469)**：标记肢体在巨型的左侧（否则在右侧）

### 客户端消费端

客户端在 3 个场景消费 COLOSSAL：

1. **DisplayCardsInToolip — 关联卡牌展示**：`HasRelatedCards()` 方法中检查实体是否有 COLOSSAL、DISPLAY_CARD_ON_MOUSEOVER、DISPLAY_ENTITY_ON_MOUSEOVER 等 tag，决定是否展示关联卡牌的 tooltip
2. **HistoryManager — 变形 tile 抑制**：当 lastTransformed 实体是巨型（COLOSSAL）时，跳过创建变形 tile（避免巨型随从的变形历史重复展示）
3. **ZoneHand — 手牌位置判定**：手牌中巨型随从的卡牌是否偏左——通过 `COLOSSAL && COLOSSAL_LIMB_ON_LEFT` 组合判断

### 值的来源

dbf 静态数据。CARD_TAG 中有 30 条记录，全部值为 1（布尔语义），部分记录 `isReferenceTag=1`。

### 生命周期

- 对局开始：从 dbf 初始化（卡牌定义的巨型属性）
- 打出时：服务端创建关联的肢体随从
- 客户端：HasTag 查询用于 tooltip 展示、历史记录处理、手牌布局

## 代码引用

### GAME_TAG.cs — enum 定义（行 1649-1653）
```csharp
// Token: 0x04010CEB RID: 68843
COLOSSAL = 2247,
// Token: 0x04010CEC RID: 68844
COLOSSAL_LIMB,
// sequential ID = 2248
// Token: 0x04010CED RID: 68845
COLOSSAL_LIMB_ON_LEFT = 2469,
```

### DisplayCardsInToolip.cs — `HasRelatedCards()`（行 261）
```csharp
private bool HasRelatedCards()
{
    Entity entity = this.m_ownerCard.GetEntity();
    return entity != null && (entity.HasTag(GAME_TAG.COLOSSAL)
        || entity.HasTag(GAME_TAG.DISPLAY_CARD_ON_MOUSEOVER)
        || entity.HasTag(GAME_TAG.DISPLAY_ENTITY_ON_MOUSEOVER)
        || entity.IsHero());
}
```
判断卡牌是否需要展示关联卡牌 tooltip——巨型是触发条件之一（与其他 tooltip tag 并列）。

### DisplayCardsInToolip.cs — `IsColossalLimbOnTheLeft()`（行 271）
```csharp
if ((entityDef != null && entityDef.HasTag(GAME_TAG.COLOSSAL_LIMB_ON_LEFT))
    || (entity != null && entity.HasTag(GAME_TAG.COLOSSAL_LIMB_ON_LEFT)))
{
    return true;
}
```
遍历关联卡牌的 actor 列表，判断是否有肢体标记为左侧位置。

### HistoryManager.cs — 巨型变形 tile 抑制（行 1069）
```csharp
if (originalEntity != null && originalEntity.HasTag(GAME_TAG.COLOSSAL)
    && this.m_lastTransformed == originalEntity)
{
    flag = true;
}
```
巨型随从的 lastTransformed 判定——如果 transform tile 的源头是巨型，标记为已处理，避免重复创建变形 tile。

### ZoneHand.cs — 手牌位置判定（行 582-584）
```csharp
Entity entity = card.GetEntity();
if (entity.HasTag(GAME_TAG.COLOSSAL))
{
    return entity.HasTag(GAME_TAG.COLOSSAL_LIMB_ON_LEFT);
}
```
手牌中巨型随从卡牌位置的判定：巨型 + 有 COLOSSAL_LIMB_ON_LEFT → 卡牌偏左；否则默认偏右。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COLOSSAL_LIMB | 2248 | 巨型肢体标记——与 COLOSSAL 配对，标记肢体随从 |
| COLOSSAL_LIMB_ON_LEFT | 2469 | 巨型肢体在左侧——与 COLOSSAL 组合判断手牌位置 |
| DISPLAY_CARD_ON_MOUSEOVER | 1078 | 同类卡牌 tooltip 展示 tag——与 COLOSSAL 在 HasRelatedCards 中并列 |
| DISPLAY_ENTITY_ON_MOUSEOVER | ? | 同类实体 tooltip 展示 tag——与 COLOSSAL 在 HasRelatedCards 中并列 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 不存在 | 非巨型随从 |
| 1 | 巨型随从主体 |

dbf 中 30 条记录，全部值为 1。部分 `isReferenceTag=1`。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 巨型随从打出时服务端如何创建/关联肢体 | 客户端仅消费 COLOSSAL/COLOSSAL_LIMB tag，肢体创建逻辑在服务端 power 脚本 | 客户端 ZoneHand/DisplayCardsInToolip 展示肢体，说明服务端确实创建了它们 |
| 2 | COLOSSAL 肢体在战场的排列逻辑（左/右/上/下等完整布局） | 客户端仅展示了 COLOSSAL_LIMB_ON_LEFT 影响手牌位置；战场的完整布局未在搜索文件中体现 | ZoneHand.cs 暗示了左/右区分；可能有更多布局逻辑在未搜索的 UI 文件中 |
