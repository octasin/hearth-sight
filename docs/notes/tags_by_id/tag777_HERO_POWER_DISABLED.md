# HERO_POWER_DISABLED (777)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证 — HasTag 存在

## 机制

HERO_POWER_DISABLED 是一个布尔型状态 tag，用于标记英雄技能被禁用。客户端在 3 个文件中消费此 tag，涵盖禁用判定、UI 响应和事件转发：

1. **禁用判定**：`Entity.IsDisabledHeroPower()` 检查英雄技能实体自身是否 `HasTag(HERO_POWER_DISABLED)`，或（非额外英雄技能时）检查控制者实体是否拥有此 tag。任一条件满足即判定英雄技能已禁用。

2. **视觉响应**：`Card.OnTagChanged()` 在 tag 变化时，如果新值为 HERO_POWER_DISABLED，调用 `HandleHeroPowerDisabledTagChanged(change)` 处理 UI 更新（如灰化英雄技能按钮）。

3. **事件转发**：`Player` 的 tag 变化处理中，当自身获得 HERO_POWER_DISABLED 变化时，将事件转发到英雄技能卡片的 `HandleHeroPowerDisabledTagChanged()`，确保 Player 级别的禁用能触发对应卡片的视觉更新。

写入方未在客户端代码中——tag 值由服务端设置，推测在卡牌效果（如对手英雄技能被禁用）触发时写入。客户端仅为读取和 UI 响应。

## 代码引用

### Entity.cs — IsDisabledHeroPower()（行：3881-3883）

```csharp
// Token: 0x06013020 RID: 77856 RVA: 0x00662B1C File Offset: 0x00660D1C
public bool IsDisabledHeroPower()
{
    return base.IsHeroPower() && (base.HasTag(GAME_TAG.HERO_POWER_DISABLED) || (this.GetController() != null && !base.HasTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX) && this.GetController().HasTag(GAME_TAG.HERO_POWER_DISABLED)));
}
```

核心判定逻辑：英雄技能实体自身或控制者拥有此 tag 即禁用。额外英雄技能（有 ADDITIONAL_HERO_POWER_INDEX）不检查控制者。

### Card.cs — OnTagChanged()（行：2998, 3065-3074）

```csharp
if (tag <= GAME_TAG.HERO_POWER_DISABLED)
{
    // ... nested if-else chain ...
}
// ...
if (tag != GAME_TAG.HERO_POWER_DISABLED)
{
    goto IL_A24;
}
if (this.GetEntity() != null)
{
    this.HandleHeroPowerDisabledTagChanged(change);
    goto IL_A24;
}
goto IL_A24;
```

在 OnTagChanged 的长 if-else 链中匹配 HERO_POWER_DISABLED，调用 `HandleHeroPowerDisabledTagChanged` 触发 UI 更新。

### Player.cs — tag 变化路由（行：1268-1286）

```csharp
if (tag != GAME_TAG.HERO_POWER_DISABLED)
{
    if (tag != GAME_TAG.MARK_OF_EVIL)
    {
        return;
    }
    this.GetOrCreateMarkOfEvilCounter().OnMarksChanged(change.newValue);
    return;
}
else
{
    Card heroPowerCard3 = this.GetHeroPowerCard();
    if (heroPowerCard3 != null && heroPowerCard3.GetEntity() != null)
    {
        heroPowerCard3.HandleHeroPowerDisabledTagChanged(change);
        return;
    }
    return;
}
```

Player 收到 tag 变化时，转发到英雄技能卡片的 `HandleHeroPowerDisabledTagChanged`。

### GAME_TAG.cs — 枚举定义（行：1429）
```csharp
HERO_POWER_DISABLED = 777,
```

## 值语义

- **类型**：布尔（0 = 未禁用，非 0 = 已禁用）
- **作用对象**：可设置在英雄技能实体（直接禁用该技能）或 Player 实体（禁用该玩家的英雄技能，额外技能除外）
- **生命周期**：客户端只读。写入由服务端控制——推测在卡牌效果禁用/恢复英雄技能时设置/清除。`IsDisabledHeroPower()` 在两个层级检查此 tag，实现了"实体级禁用"和"玩家级禁用"两层语义。tag 的清除时机（什么条件触发恢复）未在客户端代码中暴露。

## dbf 数据

无 dbf 记录——纯运行时 tag，不在任何卡牌上静态配置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ADDITIONAL_HERO_POWER_INDEX | 3919 | 在 IsDisabledHeroPower() 中引用——拥有此 tag 的英雄技能不检查控制者的 HERO_POWER_DISABLED |
