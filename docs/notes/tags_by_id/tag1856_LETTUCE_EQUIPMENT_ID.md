# LETTUCE_EQUIPMENT_ID (1856)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

存储佣兵战纪中装备实体的装备 ID。值为 `LettuceEquipmentTierDbfRecord`（装备层级）或 `LettuceMercenaryEquipmentDbfRecord`（佣兵装备）dbf 表的记录 ID，用于查询装备的详细配置（如是否在佣兵卡牌上显示装备文本）。

客户端有两处消费：
1. **`ShouldShowEquipmentTextOnMerc()`**：判断当前装备是否需要在佣兵头像上显示装备描述文本。值为 0 表示无装备；否则查询 `LettuceEquipmentTierDbfRecord` 的 `ShowTextOnMerc` 字段。
2. **`GetEquipmentEntity()`**：获取当前装备对应的对局实体对象。遍历佣兵的能力实体列表，查找与 `LETTUCE_EQUIPMENT_ID` 和 `LETTUCE_PARENT_EQUIPMENT_ID` 匹配的实体。

### 值的来源

dbf 无 CARD_TAG 记录——运行时由服务端根据佣兵当前选择的装备动态设置。客户端不写入此 tag。

### 生命周期

对局开始时由服务端设置，客户端在对局中读取以获取装备信息。对局中可能随着更换装备而变化。

## 代码引用

### Entity.cs — `ShouldShowEquipmentTextOnMerc()`（行：3719-3728）

```csharp
public bool ShouldShowEquipmentTextOnMerc()
{
    int tag = base.GetTag(GAME_TAG.LETTUCE_EQUIPMENT_ID);
    if (tag == 0)
    {
        return false;
    }
    LettuceEquipmentTierDbfRecord equipmentTierFromCardID = GameDbf.GetIndex().GetEquipmentTierFromCardID(tag);
    return equipmentTierFromCardID != null && equipmentTierFromCardID.ShowTextOnMerc;
}
```

读取装备 ID 后查询 dbf，检查装备层级记录中的 `ShowTextOnMerc` 字段。值为 0（无装备）或记录不存在/不显示文本时返回 false。

### Entity.cs — `GetEquipmentEntity()`（行：3808-3817）

```csharp
public global::Entity GetEquipmentEntity()
{
    int tag = base.GetTag(GAME_TAG.LETTUCE_EQUIPMENT_ID);
    if (tag == 0)
    {
        return null;
    }
    foreach (int id in this.GetLettuceAbilityEntityIDs())
    {
        global::Entity entity = GameState.Get().GetEntity(id);
```

遍历佣兵的能力实体 ID 列表，查找对局中的实体对象，通过比较 tag 值匹配当前的装备实体。值为 0 时直接返回 null。

### GAME_TAG.cs — 枚举定义（行：2069）

```csharp
LETTUCE_EQUIPMENT_ID = 1856,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_IS_EQUPIMENT | 1855 | 类型区分：判断实体是否为装备类型，与 LETTUCE_EQUIPMENT_ID（指向具体装备数据）配合使用 |
| LETTUCE_PARENT_EQUIPMENT_ID | — | 同方法使用：GetEquipmentEntity() 中也用此 tag 匹配装备实体 |

## 值语义

**类型**：数值（dbf 记录 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无装备——装备文本不显示，无法获取装备实体 |
| LettuceEquipmentTier dbf 记录 ID | 当前装备的层级配置记录，决定是否在佣兵头像上显示装备描述 |
