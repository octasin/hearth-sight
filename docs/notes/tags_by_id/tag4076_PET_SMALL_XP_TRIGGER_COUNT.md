# PET_SMALL_XP_TRIGGER_COUNT (4076)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

记录宠物（Pet）获得的**小额经验值触发次数**。宠物经验系统分为三个等级（Small/Medium/Large Xp），每次宠物触发小额经验事件时，此 tag 值递增。

在 `PetControllerGame` 中计算宠物当前等级时，将触发次数乘以对应的经验值量（`SmallXp`、`MediumXp`、`LargeXp`），与基础经验值（`CurrentXp`）相加得到总经验值。然后与 `PetLevelDbfRecord` 的 `NextXpNeeded` 比较，逐级提升宠物等级。

此 tag 与 `PET_MEDIUM_XP_TRIGGER_COUNT` 和 `PET_LARGE_XP_TRIGGER_COUNT` 组成宠物等级经验系统，且都在 `Card.OnTagChanged()` 中触发 UI 更新。

值的来源：此 tag 在客户端代码中仅被读取（GetTag），写入方未在客户端代码中。值由服务端在宠物触发经验事件时递增。

## 代码引用

### PetControllerGame.cs — 宠物等级计算（行：822-826）

```csharp
heldXp = petInfo.CurrentXp;
if (record.XpInfoRecord != null)
{
	heldXp += Mathf.Max(0, record.XpInfoRecord.SmallXp * entity2.GetTag(GAME_TAG.PET_SMALL_XP_TRIGGER_COUNT));
	heldXp += Mathf.Max(0, record.XpInfoRecord.MediumXp * entity2.GetTag(GAME_TAG.PET_MEDIUM_XP_TRIGGER_COUNT));
	heldXp += Mathf.Max(0, record.XpInfoRecord.LargeXp * entity2.GetTag(GAME_TAG.PET_LARGE_XP_TRIGGER_COUNT));
}
```

总经验 = 基础经验 + SmallXp * 次数 + MediumXp * 次数 + LargeXp * 次数。`Mathf.Max(0, ...)` 防止负值。

### Card.cs — `OnTagChanged()`（行：3431）

此 tag 的变化触发 Card UI 更新（宠物经验值变化时刷新显示）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PET_MEDIUM_XP_TRIGGER_COUNT | - | 同系统——中等经验触发计数 |
| PET_LARGE_XP_TRIGGER_COUNT | - | 同系统——大量经验触发计数 |

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 未触发小额经验事件 |
| N (>0) | 已触发 N 次小额经验，贡献 N * SmallXp 总经验 |

值由服务端管理，dbf 无静态配置记录（经验值量来自 PetXpInfoRecord）。
