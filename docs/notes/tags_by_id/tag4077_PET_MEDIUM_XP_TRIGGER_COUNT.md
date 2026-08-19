# PET_MEDIUM_XP_TRIGGER_COUNT (4077)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

记录宠物获得的**中等经验值触发次数**。与 `PET_SMALL_XP_TRIGGER_COUNT` (4076) 和 `PET_LARGE_XP_TRIGGER_COUNT` (4078) 组成三级经验系统。

在 `PetControllerGame` 的宠物等级计算中：`heldXp += MediumXp * GetTag(PET_MEDIUM_XP_TRIGGER_COUNT)`。每次宠物触发中等经验事件，服务端递增此 tag，客户端的宠物等级随累计经验值提升。

值的来源：客户端仅读取，值由服务端管理。

## 代码引用

### PetControllerGame.cs（行：825）

```csharp
heldXp += Mathf.Max(0, record.XpInfoRecord.MediumXp * entity2.GetTag(GAME_TAG.PET_MEDIUM_XP_TRIGGER_COUNT));
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PET_SMALL_XP_TRIGGER_COUNT | 4076 | 同系统——小额经验计数 |
| PET_LARGE_XP_TRIGGER_COUNT | 4078 | 同系统——大量经验计数 |

## 值语义

**类型**：数值（计数器）。值由服务端管理。
