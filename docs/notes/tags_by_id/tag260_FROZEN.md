# FROZEN (260)

> **Tier 1** 🔵 | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` → 56 条记录 (CARD_TAG 55 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 55 cards

## 机制

FROZEN（冻结）是炉石核心状态之一。被冻结的随从失去下一次攻击机会——冻结在己方回合开始时被"消耗"：随从若能攻击则无法行动，若已 exhausted 也无影响。冻结在失去一次攻击机会后自动解除。

55 张卡牌在 CARD_TAG 中静态携带此 tag，值均为 1，全部 55 条均为 isReferenceTag（引用 tag）——说明卡牌通过引用其他实体的 FROZEN 状态来获得冻结效果，而非直接定义。KEYWORD_TEXT 中对应关键词 `GLOBAL_KEYWORD_FROZEN`，tooltip 顺序为 41000。

客户端通过 `IsFrozen()` 方法（EntityBase.cs）读取此 tag，用于 UI 视觉反馈（冰封特效）和关键词提示面板。

### 值的来源

值由服务端通过 Power 脚本设置。dbf 中所有 55 条记录均为引用 tag，值均为 1。冻结是一个运行时效果，不是卡牌固有属性。

### 生命周期

服务端在冻结效果触发时设置 FROZEN = 1。己方回合开始时，服务端检查冻结随从：若随从可攻击则阻止攻击并清除冻结；若随从已 exhausted 则不清除，冻结保留到下次能攻击时。客户端仅读取显示状态。

## 代码引用

### EntityBase.cs — `IsFrozen()`（行：314-317）
```csharp
public bool IsFrozen()
{
    return this.HasTag(GAME_TAG.FROZEN);
}
```
全局冻结状态判断。

### Actor.cs — 冻结视觉效果检查（行：1621-1626）
```csharp
bool flag = this.m_entity.HasTag(GAME_TAG.FROZEN);
bool flag2 = this.m_entity.HasTag(GAME_TAG.REBORN);
bool flag3 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag4 = this.m_entity.HasTag(GAME_TAG.DORMANT);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag6 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
```
Actor 外观系统检查冻结状态以显示冰封视觉特效。

### Actor.cs — 多 tag 视觉状态汇总检查（行：1661-1670）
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
同一方法中另一个位置检查冻结状态。

### TooltipPanelManager.cs — 酒馆战棋冻结提示（行：1947-1950）
```csharp
if (tag == GAME_TAG.FROZEN)
{
    this.SetupKeywordPanel(GAME_TAG.BACON_FREEZE_TOOLTIP);
    return true;
}
```
酒馆战棋中冻结状态使用独立的提示面板（BACON_FREEZE_TOOLTIP）。

### TutorialKeywordManager.cs — 教程关键词面板（行：115-116）
```csharp
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.FROZEN);
this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.FREEZE);
```
教程中展示冻结关键词面板，FROZEN 和 FREEZE 分别独立显示。

### GAME_TAG.cs — 枚举定义（行：925）
```csharp
FROZEN = 260,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 55 | 全部值为 1，布尔型标记；55 条 isReferenceTag=1（100% 引用 tag） |
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_FROZEN`，文本键 `GLOBAL_KEYWORD_FROZEN_TEXT`，tooltip 顺序 41000 |

**值分布**：`{1: 55}` — 仅布尔型标记，值为 1 表示"已冻结"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_ATTACK | 227 | 冻结效果的本质——阻止随从攻击 |
| FREEZE | 208 | 冻结的"施加"机制——FREEZE tag 标记能造成冻结效果的实体 |
| CANT_BE_FROZEN | 264 | 互补——264 阻止冻结，FROZEN 是冻结的"已被施加"状态 |
| BACON_FREEZE_TOOLTIP | 2455 | 酒馆战棋中使用的冻结提示面板 tag |

## 值语义

**类型**：布尔（所有 dbf 和代码引用均视为存在性标记）

| 值 | 含义 |
|----|------|
| 0 | 未冻结 |
| 1 | 已冻结（失去下一次攻击机会） |
