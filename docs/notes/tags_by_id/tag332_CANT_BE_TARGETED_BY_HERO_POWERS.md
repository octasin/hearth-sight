# CANT_BE_TARGETED_BY_HERO_POWERS (332)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

CANT_BE_TARGETED_BY_HERO_POWERS 阻止实体被英雄技能（Hero Power）选为目标。它是 HasTag 型布尔 tag——实体有此 tag 时，客户端的 `CanBeTargetedByHeroPowers()` 方法返回 false，从而阻止英雄技能指向该实体。

此 tag 与同类 tag 形成"不可指定"系列：
- `CANT_BE_TARGETED_BY_SPELLS` (331? 实际是另一个 tag)——阻止被法术指定
- `UNTOUCHABLE` (320)——阻止被所有效果指定（最强的不可指定标记）
- `ELUSIVE`（实际关键词）——等同于 CANT_BE_TARGETED_BY_SPELLS + CANT_BE_TARGETED_BY_HERO_POWERS 的组合

在 Priest 的"时光回溯"（Rewind）效果中，此 tag 被列入"保留 tag 列表"——当对局状态被回溯时，实体上的此 tag 不会被清除，与其他关键词能力（LIFESTEAL、POISONOUS、RUSH、WINDFURY 等）一起保留。这表明游戏将 CANT_BE_TARGETED_BY_HERO_POWERS 视为**关键词级别的能力标记**，而非临时状态。

dbf 无记录——此 tag 是纯运行时 tag。推测由战吼、光环（aura）、或其他卡牌效果在运行时设置（如随从的"无法被英雄技能指定"效果），写入由服务端控制。

### 值的来源

运行时动态设置。客户端无 SetTag——推测服务端根据卡牌效果/光环写入。写入方未在客户端代码中。

### 生命周期

推测在实体获得"无法被英雄技能指定"效果时设置，效果失效时清除。RewindGameSpellController 的保留列表表明此 tag 在回溯时存续——它不是一个在每个回合/阶段重置的临时标记。

## 代码引用

### EntityBase.cs — `CanBeTargetedByHeroPowers()`（行：206-209）

```csharp
public bool CanBeTargetedByHeroPowers()
{
    return !this.HasTag(GAME_TAG.CANT_BE_TARGETED_BY_HERO_POWERS) && !this.HasTag(GAME_TAG.UNTOUCHABLE);
}
```

EntityBase 提供标准判定方法：同时检查 CANT_BE_TARGETED_BY_HERO_POWERS 和 UNTOUCHABLE。任一 tag 存在即阻止指定。注意与相邻的 `CanBeTargetedBySpells()`（行 200-203）对比——后者检查 CANT_BE_TARGETED_BY_SPELLS + UNTOUCHABLE，两者模式相同但检查不同的 tag。

### RewindGameSpellController.cs — 回溯保留列表（行：208）

```csharp
// 时光回溯效果保留的 tag 列表（部分）
GAME_TAG.LIFESTEAL,
GAME_TAG.TRIGGER_VISUAL,
GAME_TAG.POISONOUS,
GAME_TAG.BATTLECRY,
GAME_TAG.SPELLPOWER,
GAME_TAG.RUSH,
GAME_TAG.WINDFURY,
GAME_TAG.ELUSIVE,
GAME_TAG.CANT_BE_TARGETED_BY_HERO_POWERS,
GAME_TAG.ELITE,
GAME_TAG.STEALTH,
...
```

在 RewindGameSpellController 中，此 tag 被列入"保留 tag 列表"——时光回溯不会清除这些 tag。列表中包含 LIFESTEAL、POISONOUS、RUSH、WINDFURY、ELUSIVE 等关键词能力 tag，说明 CANT_BE_TARGETED_BY_HERO_POWERS 被视作同级别的能力标记。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_BE_TARGETED_BY_SPELLS | 321 (推测) | 同类不可指定 tag——EntityBase 中相邻方法 `CanBeTargetedBySpells()` 检查此 tag |
| UNTOUCHABLE | 320 | EntityBase 中两个 `CanBeTargetedBy*` 方法均检查此 tag 作为兜底条件 |
| ELUSIVE | — | 游戏关键词，效果等同于 CANT_BE_TARGETED_BY_SPELLS + CANT_BE_TARGETED_BY_HERO_POWERS 组合。RewindGameSpellController 列表中与 332 相邻 |

## 值语义

**类型**：布尔（HasTag 检测）

| 值 | 含义 |
|----|------|
| 0 / 无此 tag | 实体可被英雄技能指定 |
| 1 / 有此 tag | 实体不可被英雄技能指定 |
