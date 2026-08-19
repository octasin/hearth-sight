# PARENT_CARD (316)

> **Tier 1** 🔵 (客户端可验证) | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag, HasTag], 4 files, 9 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

PARENT_CARD 存储一个实体的父实体 ID（entity ID），用于建立实体间的父子关系。当 PARENT_CARD 值非零时，当前实体是值为该 ID 的另一实体的子卡（sub-card）。

客户端在多个层面消费此 tag：

1. **父子关系建立**：`Entity.OnRealTimeTagChanged` 在 PARENT_CARD 值变化时调用 `SetRealTimeParentEntityId`，将当前实体注册为新父实体的子卡
2. **旧关系清理**：`Entity.OnTagChanged` 在旧值非零时通知旧父实体 `RemoveSubCard`
3. **父子查询**：`GetParentEntity()` 便捷方法通过 PARENT_CARD 值反查父实体
4. **全量重建**：`GameState.ForceUpdateAllSubcards()` 遍历所有实体，对 PARENT_CARD 非零的调用 `AddSubCard` 恢复父子关系
5. **UI 过滤**：`MercenariesAbilityTray` 用 `HasTag(PARENT_CARD)` 排除子卡技能，只计算独立技能数量
6. **历史记录**：`HistoryManager` 读取 PARENT_CARD 获取父实体信息用于展示

这是一个纯运行时 tag——dbf 无记录，推测值由服务端在实体创建/关联变更时写入。

### 值的来源

推测值由服务端在对局中写入，存储父实体的 entity ID（整数）。值为 0 表示无父实体（独立实体）。

### 生命周期

推测服务端在实体创建时设置（如 Titan 技能子卡、附魔、佣兵子技能等）。当父实体被移除或关系变更时，值可能更新。父实体被移除时子卡 PARENT_CARD 的具体行为、以及什么条件下 tag 会被清回 0，客户端代码中未暴露。

## 代码引用

### Entity.cs — `GetParentEntity()`（行：2564-2573）

```csharp
public global::Entity GetParentEntity()
{
    int tag = base.GetTag(GAME_TAG.PARENT_CARD);
    GameState gameState = GameState.Get();
    if (gameState == null)
    {
        return null;
    }
    return gameState.GetEntity(tag);
}
```

便捷方法：读取 PARENT_CARD 值作为 entity ID，从 GameState 查找并返回父实体。

### Entity.cs — `OnRealTimeTagChanged()` 父子关系建立（行：212-224）

```csharp
if (tag <= GAME_TAG.PARENT_CARD)
{
    if (tag == GAME_TAG.ARMOR)
    {
        this.SetRealTimeArmor(change.Value);
        return;
    }
    if (tag != GAME_TAG.PARENT_CARD)
    {
        return;
    }
    this.SetRealTimeParentEntityId(change.Value);
    return;
}
```

实时 tag 更新处理器——当 PARENT_CARD 值变化时，调用 `SetRealTimeParentEntityId` 建立与父实体的关联。

### Entity.cs — `OnTagChanged()` 旧父实体清理（行：897-910）

```csharp
if (tag != GAME_TAG.PARENT_CARD)
{
    if (tag != GAME_TAG.HERO_POWER)
    {
        return;
    }
}
else
{
    global::Entity entity3 = GameState.Get().GetEntity(change.oldValue);
    if (entity3 != null)
    {
        entity3.RemoveSubCard(this);
```

当 PARENT_CARD 变化时，用 `change.oldValue` 找到旧父实体并通知其移除子卡关系。

### Entity.cs — `InitRealTimeValues()` 批量初始化（行：2887-2903）

```csharp
else if (name <= GAME_TAG.PARENT_CARD)
{
    if (name == GAME_TAG.ZONE_POSITION)
    {
        this.SetRealTimeZonePosition(tag.Value);
        continue;
    }
    if (name == GAME_TAG.ARMOR)
    {
        this.SetRealTimeArmor(tag.Value);
        continue;
    }
    if (name != GAME_TAG.PARENT_CARD)
    {
        continue;
    }
```

实体初始化时批量处理所有 tag，PARENT_CARD 被处理为实时值。

### GameState.cs — `ForceUpdateAllSubcards()`（行：6107-6120）

```csharp
public void ForceUpdateAllSubcards()
{
    foreach (global::Entity entity in this.m_entityMap.Values)
    {
        if (entity != null)
        {
            int tag = entity.GetTag(GAME_TAG.PARENT_CARD);
            if (tag != 0)
            {
                global::Entity entity2 = this.GetEntity(tag);
                if (entity2 != null && entity2.AddSubCard(entity))
                {
                    Log.Gameplay.PrintError("Adding a missing subcard entity={0} parent={1} ", ...);
```

全量重建父子关系——遍历所有实体，PARENT_CARD 非零且父实体存在时调用 `AddSubCard` 恢复关系。

### HistoryManager.cs — 历史记录展示（行：1327-1334）

```csharp
int tag = duplicatedEntity.GetTag(GAME_TAG.PARENT_CARD);
global::Entity entity = null;
if (tag != 0)
{
    global::Entity entity2 = GameState.Get().GetEntity(tag);
    if (entity2 != null && !entity2.IsTitan())
    {
        entity = entity2;
```

历史记录面板创建时读取 PARENT_CARD 以获取父实体信息（但 Titan 的父实体被排除）。

### MercenariesAbilityTray.cs — 子卡排除（行：265-277）

```csharp
int num = 0;
foreach (Card card in this.m_abilityCards)
{
    if (!(card == null))
    {
        Entity entity = card.GetEntity();
        if (entity != null && !entity.HasTag(GAME_TAG.PARENT_CARD))
        {
            num++;
        }
    }
}
return num;
```

统计佣兵技能数量时，用 `HasTag(PARENT_CARD)` 排除有父实体的子技能卡片，只计数独立技能。

### GAME_TAG.cs — 枚举定义（行：993）

```csharp
PARENT_CARD = 316,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LINKED_ENTITY | 318 | 同样存储 entity ID 引用，功能相似的另一种实体关联 tag |
| HERO_POWER | 210 | 同一 OnTagChanged 分支的相邻 tag（代码结构相邻，非功能关联） |
| ZONE_POSITION | 319 | 同一 InitRealTimeValues 分支的相邻 tag（代码结构相邻，非功能关联） |
| ARMOR | 292 | 同一 OnRealTimeTagChanged 分支的相邻 tag（代码结构相邻，非功能关联） |

## 值语义

**类型**：数值（entity ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无父实体——独立实体（非子卡） |
| 非零整数值 | 父实体的 entity ID |

`GetParentEntity()` 将非零值作为 ID 调用 `GameState.GetEntity()` 查找父实体。`HasTag(PARENT_CARD)` 用于判断实体是否为子卡（MercenariesAbilityTray 排除逻辑）。
