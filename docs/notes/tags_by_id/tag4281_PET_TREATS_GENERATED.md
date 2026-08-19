# PET_TREATS_GENERATED (4281)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: GetTag, 2 files, 2 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 记录一个宠物已生成的零食总数。与 `PET_TREATS_FED`（已喂食数）配对使用，两者共同驱动宠物的升级进度——已生成零食数达到阈值时触发宠物升级（从小型到中型、大型）。

写入方由服务端控制——客户端不在 C# 代码中写入此 tag，仅在 `PetTreat.UpdateServerTreatCount()` 中通过 `TryGetTag` 读取并缓存到本地字段 `m_serverTreatsGenerated`，以及在 `Card` 的 `OnTagChanged` 处理器中检测变化以触发 UI 刷新。

### 值的来源

运行时整数，由服务端维护。客户端从实体读取并缓存。

### 生命周期

对局期间由服务端递增（每次生成零食 +1）。客户端在零食交互时读取最新值判断升级进度。

## 代码引用

### Card.cs — tag change handler（行 3384）

```csharp
else if (tag <= GAME_TAG.PET_TREATS_GENERATED)
{
    if (tag <= GAME_TAG.BACON_TURNS_TILL_ACTIVE)
    {
        if (tag != GAME_TAG.PET_EVENT_ID)
        {
            if (tag != GAME_TAG.BACON_TURNS_TILL_ACTIVE)
            {
                goto IL_A24;
            }
            if (!(this.m_actor != null))
```

在 Card 的 OnTagChanged 庞大 switch 逻辑中，`PET_TREATS_GENERATED` 的变化触发宠物相关 UI 更新。此处用 `tag <= GAME_TAG.PET_TREATS_GENERATED` 做范围比较。实际处理逻辑与 `PET_TREATS_FED` 共享后续分支。

### PetTreat.cs — `UpdateServerTreatCount()`（行 85）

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

从宠物实体上通过 `TryGetTag` 读取服务端同步的已生成零食数，缓存到本地字段 `m_serverTreatsGenerated`。若实体上无此 tag，默认值为 0。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PET_TREATS_FED | 4280 | 同一代码块中同时读取——已生成 vs 已喂食，差值 = 可用零食 |
| PET_SMALL_XP_TRIGGER_COUNT | 4076 | 同一 OnTagChanged 区域，宠物经验升级阈值 |
| PET_MEDIUM_XP_TRIGGER_COUNT | 4077 | 同上 |
| PET_LARGE_XP_TRIGGER_COUNT | 4078 | 同上 |
| PET_EVENT_ID | 4038 | 同一 OnTagChanged 区域 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 尚未生成任何零食 |
| N | 已生成 N 个零食 |
