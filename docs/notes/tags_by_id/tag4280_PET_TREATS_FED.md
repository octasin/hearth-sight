# PET_TREATS_FED (4280)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: GetTag, 2 files, 2 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 记录一个宠物已被喂食的零食数量。在宠物实体上维护，由客户端从服务端同步后读取，用于驱动宠物零食相关的 UI 更新。

写入方由服务端控制——客户端不在 C# 代码中写入此 tag，仅在 `PetTreat.UpdateServerTreatCount()` 中通过 `TryGetTag` 读取并缓存到本地字段 `m_serverTreatsFed`，以及在 `Card` 的 `OnTagChanged` 处理器中检测该 tag 的变化以触发 UI 刷新。

### 值的来源

运行时整数，由服务端维护。客户端从实体读取并缓存。

### 生命周期

对局期间由服务端逐步递增（每次喂食 +1）。客户端在零食交互时读取最新值以判断是否达到升级阈值。

## 代码引用

### Card.cs — tag change handler（行 3437）

```csharp
if (tag - GAME_TAG.PET_TREATS_FED > 1)
{
    goto IL_A24;
}
if (!(this.m_actor != null) || !(this.m_actor.m_petController != null))
{
    goto IL_A24;
}
PetControllerGame petControllerGame2 = this.m_actor.m_petController as PetControllerGame;
if (petControllerGame2 == null)
{
```

在 Card 的 OnTagChanged 庞大 switch 逻辑中，`PET_TREATS_FED` 的变化触发宠物控制器 UI 更新。此处用 `tag - GAME_TAG.PET_TREATS_FED > 1` 做范围检查——与关联的 `PET_TREATS_GENERATED` 共享同一处理分支。

### PetTreat.cs — `UpdateServerTreatCount()`（行 89）

```csharp
public void UpdateServerTreatCount()
{
    if (base.OwnerPet == null)
    {
        return;
    }
    if (base.OwnerPet.GetEntity() == null)
    {
        return;
    }
    if (!base.OwnerPet.TryGetTag(GAME_TAG.PET_TREATS_GENERATED, out this.m_serverTreatsGenerated))
    {
        this.m_serverTreatsGenerated = 0;
    }
    if (!base.OwnerPet.TryGetTag(GAME_TAG.PET_TREATS_FED, out this.m_serverTreatsFed))
    {
        this.m_serverTreatsFed = 0;
    }
}
```

从宠物实体上通过 `TryGetTag` 读取服务端同步的已喂食零食数，缓存到本地字段 `m_serverTreatsFed`。若实体上无此 tag，默认值为 0。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PET_TREATS_GENERATED | 4281 | 同一代码块中同时读取，分别记录已生成零食数和已喂食零食数 |
| PET_SMALL_XP_TRIGGER_COUNT | 4076 | 同一 OnTagChanged 区域，宠物经验升级阈值 |
| PET_MEDIUM_XP_TRIGGER_COUNT | 4077 | 同上，宠物中等经验阈值 |
| PET_LARGE_XP_TRIGGER_COUNT | 4078 | 同上，宠物大型经验阈值 |
| PET_EVENT_ID | 4038 | 同一 OnTagChanged 区域，宠物事件标记 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 尚未喂食任何零食 |
| N | 已喂食 N 次零食 |
