# CHARGE (197)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 216 records (CARD_TAG 207 + KEYWORD_TEXT 1 + SUBSET_RULE 8) | `_query_card_tag.py` → 207 cards

## 机制

CHARGE 是一个关键词 tag，赋予随从在被打出的当回合立即攻击的能力。正常情况下随从有一回合的"召唤疲劳"（SUMMONING_SICK），冲锋 bypass 了这个限制。

客户端消费场景较为有限：
1. `EntityBase.HasCharge()` 封装方法供各系统查询
2. TutorialKeywordManager 在教程模式中为有冲锋的卡牌设置关键词提示面板

冲锋不在 RewindGameSpellController 的优先级列表中（与 RUSH 不同——RUSH 在列表中，可推测冲锋的实际生效由服务端直接处理，客户端不需要缓存恢复冲锋状态）。

值由服务端控制。客户端只读不写。

### 值的来源

dbf 静态数据：207 张卡牌在 CARD_TAG 中预设有 CHARGE=1。KEYWORD_TEXT 提供本地化文本。8 条 SUBSET_RULE 用于卡牌子集筛选。

### 生命周期

- **写入**：服务端从 dbf 加载或通过效果赋予
- **读取**：EntityBase 查询、教程面板
- **变化**：通常是静态属性——随从天生有或无冲锋；少数效果可以赋予冲锋（但不如 RUSH 常见）
- **持久性**：永久持续直到被移除或离开战场

## 代码引用

### EntityBase.cs — `HasCharge()`（行：188-191）

```csharp
public bool HasCharge()
{
    return this.HasTag(GAME_TAG.CHARGE);
}
```

简洁的封装方法。使用 HasTag 而非 GetTag——CHARGE 是纯布尔关键词标记。

### TutorialKeywordManager.cs — 教程关键词面板（行：107-122）

```csharp
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.TAUNT);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.STEALTH);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.DIVINE_SHIELD);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.SPELLPOWER);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.ENRAGED);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.CHARGE);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.BATTLECRY);
```

CHARGE 在教程关键词面板列表中位于 ENRAGED 之后、BATTLECRY 之前——与 14 个核心关键词并列。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RUSH | 791 | 类似的关键词——打出当回合可攻击随从（但不能攻击英雄）；在 Rewind 优先级列表中有 RUSH 但无 CHARGE |
| ENRAGED | 212 | TutorialKeywordManager 列表中 CHARGE 之前的相邻关键词 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 无冲锋——需等待一回合才能攻击 |
| 1 | 具有冲锋——打出当回合即可攻击 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 207 | 207 张卡牌挂 CHARGE=1 |
| KEYWORD_TEXT | 1 | 本地化关键词文本 |
| SUBSET_RULE | 8 | 卡牌子集筛选规则 |
