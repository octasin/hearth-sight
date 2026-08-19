# PET_ID (4079)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

记录宠物实体对应的**宠物 ID**（Pet ID），客户端在棋盘上初始化宠物外观时读取。

`PetControllerBoard.SetPet()` 方法从 pet entity 上读取此 tag，根据 ID 查找 `GameDbf.Pet` 配置表获取宠物模型和动画资源。如果 entity 上该 tag 值 ≤0（未设置），则从 `PetVariantDbfRecord.PetId` 字段获取备用值——即使用 variant 关联的默认宠物 ID。

值的来源：服务端在创建 pet entity 时将此 tag 写入 entity。客户端仅读取，不写入。

## 代码引用

### PetControllerBoard.cs — `SetPet()`（行：334）

```csharp
public override void SetPet(string cardId, bool create)
{
    // ... 前置校验：cardId、animationController、actor ...
    Entity entity = this.m_actor.GetEntity();
    if (entity == null)
    {
        PetController.Logger.Log(LogLevel.Error, "SetPet: Pet entity is null", Array.Empty<object>());
        return;
    }
    int tag = entity.GetTag(GAME_TAG.PET_VARIANT_ID);
    if (tag <= 0)
    {
        PetController.Logger.Log(LogLevel.Warning, string.Format("SetPet: Finding pet variant id from alternate means in entity {0}", entity.GetEntityId()), Array.Empty<object>());
        if (!PetsManager.Get().TryGetPetVariantIdFromCardId(GameUtils.TranslateCardIdToDbId(cardId, false), out tag))
        {
            PetController.Logger.Log(LogLevel.Error, "SetPet: No valid pet variant id from card id " + cardId, Array.Empty<object>());
            return;
        }
    }
    PetVariantDbfRecord record = GameDbf.PetVariant.GetRecord(tag);
    if (record == null)
    {
        PetController.Logger.Log(LogLevel.Error, string.Format("SetPet: Cannot find pet variant {0} from pet entity tag", tag), Array.Empty<object>());
        return;
    }
    int num = entity.GetTag(GAME_TAG.PET_ID);
    if (num <= 0)
    {
        num = record.PetId;
        PetController.Logger.Log(LogLevel.Warning, string.Format("SetPet: Finding pet id from alternate means in entity {0}", entity.GetEntityId()), Array.Empty<object>());
    }
    if (!GameDbf.Pet.HasRecord(num))
    {
        PetController.Logger.Log(LogLevel.Error, string.Format("SetPet: Cannot find pet {0} from pet entity tag", num), Array.Empty<object>());
        return;
    }
    // ... 随后设置 this.PetId = num; this.PetVariantId = tag; ...
}
```

读取逻辑：先尝试 `entity.GetTag(GAME_TAG.PET_ID)` 获取宠物 ID。如果返回值 ≤0（entity 上未设置此 tag），降级到 `PetVariantDbfRecord.PetId`——即通过 variant 记录的 dbf 配置获取关联的默认宠物 ID。验证通过后存入 `this.PetId` 实例字段供后续宠物模型加载使用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PET_VARIANT_ID | 4037 | 同一方法 `SetPet()` 中读取——先获取 variant ID，通过 dbf 查到 variant 记录后再获取宠物 ID。PET_ID 为空时使用 variant 的 `PetId` 作为备用 |
| PET_EVENT_ID | 4038 | 同属宠物系统，相邻定义 |
| PET_SMALL_XP_TRIGGER_COUNT | 4076 | 同属宠物系统 |
| PET_LEVELOVERRIDE | 4452 | 同属宠物系统 |

## 值语义

**类型**：数值（宠物配置表 `GameDbf.Pet` 的主键引用）

| 值 | 含义 |
|----|------|
| ≤0 | 未设置——降级使用 `PetVariantDbfRecord.PetId` |
| N (>0) | 对应 `GameDbf.Pet` 表中该 ID 的宠物配置（外观、动画等） |

## dbf

CARD_TAG 无记录、dbf 无 `m_tagId` 记录——此 tag 为纯运行时 tag，值由服务端在创建 pet entity 时写入，不是从 dbf 静态配置加载的。`PetLevelDbfRecord`、`PetVariantDbfRecord`、`RewardItemDbfRecord` 中有同名字段 `PET_ID`，但那是 dbf 列名（`[DbfField("PET_ID")]`），与 GAME_TAG.PET_ID = 4079 无关。
