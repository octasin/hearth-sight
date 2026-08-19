# ENRAGED (212)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 44 records (CARD_TAG 43 + SUBSET_RULE 1) | `_query_card_tag.py` → 43 cards

## 机制

ENRAGED 是一个关键词 tag，标记随从具有"激怒"效果——当随从受伤（但未死亡）时触发的能力。与大多数关键词不同，ENRAGED 的判定不仅需要 tag 存在（`HasTag(GAME_TAG.ENRAGED)`），还需要实体当前有伤害（`GetDamage() > 0`）——两者同时满足才算"激怒状态"。

客户端消费场景：
1. `EntityBase.IsEnraged()` 封装了组合条件：`HasTag(ENRAGED) && GetDamage() > 0`
2. Actor 在两处独立的视觉状态方法中检查 ENRAGED 来决定卡牌视觉特效（激怒状态下的红色边框/高亮）
3. TutorialKeywordManager 在教程模式中检查并显示激怒关键词面板

值由服务端控制。客户端只读不写。

### 值的来源

dbf 静态数据：43 张卡牌在 CARD_TAG 中预设有 ENRAGED=1。1 条 SUBSET_RULE 用于子集筛选。

### 生命周期

- **写入**：卡牌创建时从 dbf 静态加载
- **读取**：EntityBase 查询（需同时检查 DAMAGE）、Actor 视觉更新（2 处）
- **变化**：ENRAGED tag 本身不变——变化的因素是 DAMAGE（受伤后 >0 触发激怒，回满血后不再激怒）
- **持久性**：卡牌生命周期内有 ENRAGED tag；激怒效果是否激活取决于 DAMAGE

## 代码引用

### EntityBase.cs — `IsEnraged()`（行：302-305）

```csharp
public bool IsEnraged()
{
    return this.HasTag(GAME_TAG.ENRAGED) && this.GetDamage() > 0;
}
```

关键实现——激怒状态的判定是 AND 组合：有 ENRAGED tag AND Damage > 0。单独的 HasTag 不足以判断是否处于激怒状态。

### Actor.cs — 视觉状态检查（行：1625 / 1661）

```csharp
// 第一处
bool flag5 = this.m_entity.HasTag(GAME_TAG.ENRAGED);

// 第二处
bool flag = this.m_entity.HasTag(GAME_TAG.ENRAGED);
```

Actor 在两处独立的视觉状态判断方法中都检查 ENRAGED——激怒状态影响卡牌的红色高亮、边框着色等视觉特效。

### TutorialKeywordManager.cs — 教程关键词面板（行：107-122）

```csharp
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.TAUNT);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.STEALTH);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.DIVINE_SHIELD);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.SPELLPOWER);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.ENRAGED);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.CHARGE);
```

ENRAGED 在教程关键词列表中位于 SPELLPOWER 之后、CHARGE 之前。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DAMAGE | 44 | `IsEnraged()` 的组合条件——ENRAGED + DAMAGE > 0 才算激怒状态 |
| ENRAGE_TOOLTIP | 1954 | 激怒关键词的 tooltip tag；可能与 ENRAGED 共用提示面板系统 |
| CHARGE | 197 | TutorialKeywordManager 列表中 ENRAGED 之后的关键词 |

## 值语义

**类型**：布尔（但效果需与 DAMAGE 组合判断）

| 值 | 含义 |
|----|------|
| 0 或不设 | 无激怒关键词 |
| 1 | 具有激怒关键词——但仅在 DAMAGE > 0 时效果才激活 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 43 | 43 张卡牌挂 ENRAGED=1 |
| SUBSET_RULE | 1 | 卡牌子集筛选规则 |
