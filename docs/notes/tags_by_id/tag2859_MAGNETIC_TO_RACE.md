# MAGNETIC_TO_RACE (2859)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 14 records (CARD_TAG 14) | `_query_card_tag.py` → 14 cards
> 🔵 客户端可验证

## 机制

MAGNETIC_TO_RACE 允许一张磁力随从磁力吸附到非机械种族的随从上。该 tag 存储一个 TAG_RACE 枚举值（如 DEMON、UNDEAD），当一张卡牌拥有此 tag 时，它可以像机械磁力吸附到机械一样，磁力吸附到该 tag 所指定种族的随从上。

在 `Entity.CanBeMagnitizedBy()` 方法中，判断逻辑为：目标随从要么本身就是 MECHANICAL 种族（标准磁力规则），要么施放磁力的 entity 拥有 MAGNETIC_TO_RACE tag 且目标随从恰好是该 tag 指定的种族。通过 GetTag 获取种族值后转型为 TAG_RACE 枚举传给 HasRace 检查。

该 tag 的值来自 dbf 卡牌静态配置（CARD_TAG 表）。14 张卡牌拥有此 tag，值分布为 UNDEAD(11) 3 张、DEMON(15) 8 张、ELEMENTAL(18) 2 张、BEAST(20) 1 张。写入方未在客户端代码中——推测值在对局中不会变化。

dbf 中的值 11、15、18、20 对应 TAG_RACE 枚举（从 INVALID=0 起自动递增，位置 11 为 UNDEAD、位置 15 为 DEMON、位置 17 为 MECHANICAL、位置 18 为 ELEMENTAL、位置 20 为 BEAST）。标准磁力仅吸附 MECHANICAL(17)。

### 值的来源

dbf 静态配置（CARD_TAG 表），在卡牌定义中预设。非运行时计算产生。

### 生命周期

对局开始时随卡牌定义加载。仅在磁力吸附操作时被 `CanBeMagnitizedBy()` 读取。当前客户端代码中未发现运行时修改此 tag 的逻辑，推测对局中值保持不变。写入方未在客户端代码中（值来自 dbf 静态配置）。

## 代码引用

### Entity.cs — `CanBeMagnitizedBy()`（行：3827-3830）

```csharp
public bool CanBeMagnitizedBy(global::Entity entity)
{
	return this.HasRace(TAG_RACE.MECHANICAL) || (entity.HasTag(GAME_TAG.MAGNETIC_TO_RACE) && this.HasRace((TAG_RACE)entity.GetTag(GAME_TAG.MAGNETIC_TO_RACE)));
}
```

消费代码：先检查目标随从是否为机械（标准磁力规则）；若不是，则检查磁力来源 entity 是否拥有 MAGNETIC_TO_RACE tag，如果有则进一步检查目标随从是否拥有该 tag 所指定的种族。GetTag 将 tag 值直接转型为 TAG_RACE 枚举后传给 HasRace 检查。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAGNETIC | 849 | 磁力关键词。`CanBeMagnitizedBy()` 中 `HasRace(TAG_RACE.MECHANICAL)` 体现了标准磁力规则——MAGNETIC_TO_RACE 在此基础上扩展为非机械种族。GAME_TAG.cs 中 `MAGNETIC = 849` |
| MODULAR | 849 | 可延伸关键词，与 MAGNETIC 共享同一枚举值（GAME_TAG.cs 行 1351: `MODULAR = 849`），同样受 `CanBeMagnitizedBy()` 中的 MAGNETIC_TO_RACE 扩展规则影响 |

## 值语义

**类型**：枚举（TAG_RACE 值）

| 值 | 种族 | 卡牌数 |
|----|------|--------|
| 11 | UNDEAD | 3 |
| 15 | DEMON | 8 |
| 18 | ELEMENTAL | 2 |
| 20 | BEAST | 1 |

## dbf

14 条记录，全部来自 CARD_TAG。值是静态配置的种族枚举值，决定磁力吸附的替代目标种族。
