# OVERRIDECARDNAME (781)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证 — GetTag 存在

## 机制

OVERRIDECARDNAME 存储一个 entityDef ID（卡牌数据库 ID），用于覆盖实体的显示名称。当 tag 值大于 0 时，实体的名称从该 ID 对应的 EntityDef 获取，而非从自身的 CardDef 构建。消费点分布在名称解析和名称变更检测中：

1. **名称解析**：`Entity.GetName()` 读取 OVERRIDECARDNAME 的值。若非零，通过 `DefLoader.Get().GetEntityDef(tag)` 加载目标 EntityDef 并返回其名称。若为零或目标 EntityDef 不存在，回退到 CardTextBuilder 构建默认名称。

2. **名称缓存与验证**：`EntityDef.UpdateEntityName()` 在实体定义更新时读取 tag 值并缓存名称（`m_cachedEntityName`）。若 tag>0，同样通过 DefLoader 加载目标 EntityDef 获取名称。`EntityDef.IsValidEntityName()` 验证缓存的名称是否与当前 tag 值一致。

3. **名称变更检测**：`Entity.IsNameChange()` 将 OVERRIDECARDNAME 列入名称变更的触发 tag 列表。当此 tag 值变化时，系统判定发生名称变更，触发名称刷新。

写入方未在客户端代码中——tag 值由服务端设置，推测在卡牌效果（如变形、复制、幻象）需要改变卡牌名称时写入。

## 代码引用

### Entity.cs — IsNameChange()（行：1410）

```csharp
private bool IsNameChange(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.CARDTYPE)
    {
        if (tag - GAME_TAG.ZONE > 1 && tag != GAME_TAG.ENTITY_ID && tag != GAME_TAG.CARDTYPE)
        {
            return false;
        }
    }
    else if (tag != GAME_TAG.ZONE_POSITION && tag != GAME_TAG.OVERRIDECARDNAME && tag != GAME_TAG.CARD_NAME_DATA_1)
    {
        return false;
    }
    return true;
}
```

OVERRIDECARDNAME 变化被判定为名称变更事件，触发后续的名称刷新逻辑。

### Entity.cs — GetName()（行：2097-2112）

```csharp
public virtual string GetName()
{
    int tag = base.GetTag(GAME_TAG.OVERRIDECARDNAME);
    EntityDef entityDef;
    if (tag > 0)
    {
        entityDef = DefLoader.Get().GetEntityDef(tag, true);
        if (entityDef != null)
        {
            return entityDef.GetName();
        }
    }
    entityDef = this.GetEntityDef();
    if (entityDef != null && entityDef.GetCardTextBuilder() != null)
    {
        return entityDef.GetCardTextBuilder().BuildCardName(this);
    }
```

核心名称解析：优先使用 OVERRIDECARDNAME 指向的 EntityDef 名称，回退到默认 CardTextBuilder。

### EntityDef.cs — UpdateEntityName()（行：342-361）

```csharp
private void UpdateEntityName()
{
    int tag = base.GetTag(GAME_TAG.OVERRIDECARDNAME);
    this.m_cachedEntityName.OverrideCardNameValue = tag;
    this.m_cachedEntityName.CardId = base.m_cardId;
    if (tag > 0)
    {
        EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
        if (entityDef != null)
        {
            this.m_cachedEntityName.Name = entityDef.GetName();
            return;
        }
    }
    if (this.GetCardTextBuilder() != null)
    {
        this.m_cachedEntityName.Name = this.GetCardTextBuilder().BuildCardName(this);
        return;
    }
    this.m_cachedEntityName.Name = CardTextBuilder.GetDefaultCardName(this);
}
```

名称缓存更新：读取 tag 值，缓存到 m_cachedEntityName，同样走 DefLoader → EntityDef 的解析链。

### EntityDef.cs — IsValidEntityName()（行：303-307）

```csharp
public bool IsValidEntityName()
{
    int tag = base.GetTag(GAME_TAG.OVERRIDECARDNAME);
    return this.m_cachedEntityName.OverrideCardNameValue == tag && this.m_cachedEntityName.CardId == base.m_cardId && !string.IsNullOrEmpty(this.m_cachedEntityName.Name);
}
```

验证缓存有效性：缓存的 OverrideCardNameValue 必须与当前 tag 值一致。

### GAME_TAG.cs — 枚举定义（行：673）
```csharp
OVERRIDECARDNAME = 781,
```

## 值语义

- **类型**：整数（entityDef ID 引用）
- **含义**：指向目标卡牌的数据库 ID。值 > 0 时，实体显示名称取自该目标卡牌；值 ≤ 0 时使用自身默认名称
- **生命周期**：客户端只读。写入由服务端控制——推测在需要改变卡牌显示名称时（变形、复制效果、幻象等）设置

## dbf 数据

无 dbf 记录——纯运行时 tag，不在任何卡牌上静态配置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARD_NAME_DATA_1 | 2890 | 在 IsNameChange() 中并列——同为名称变更触发 tag |
