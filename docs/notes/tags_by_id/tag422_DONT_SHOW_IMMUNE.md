# DONT_SHOW_IMMUNE (422)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

DONT_SHOW_IMMUNE 是一个抑制免疫视觉特效的布尔标记。当实体同时具有 IMMUNE tag 和 DONT_SHOW_IMMUNE tag 时，客户端不显示免疫的视觉特效，尽管实体在游戏逻辑上仍然具有免疫效果。注意：DONT_SHOW_IMMUNE 只在实体已有 IMMUNE tag 时才有意义——`ShouldShowImmuneVisuals()` 首要条件就是 `HasTag(GAME_TAG.IMMUNE)`，若无 IMMUNE，即使没有 DONT_SHOW_IMMUNE 也不会显示免疫视觉。

客户端唯一消费点在 `Card.ShouldShowImmuneVisuals()` 方法中：只有当实体具有 IMMUNE tag 且不具有 DONT_SHOW_IMMUNE tag 时，才返回 true 表示应显示免疫视觉特效。这是典型的"视觉覆盖"模式——tag 不改变游戏逻辑，只影响 UI 表现。

写入方未在客户端代码中。推测此 tag 由服务端在某些需要隐藏免疫视觉的场景下设置。dbf 无记录，具体哪些卡牌效果会触发此 tag 未知。

## 代码引用

### Card.cs — `ShouldShowImmuneVisuals()`（行：3747-3750）

```csharp
public bool ShouldShowImmuneVisuals()
{
    return this.m_entity != null && this.m_entity.HasTag(GAME_TAG.IMMUNE) && !this.m_entity.HasTag(GAME_TAG.DONT_SHOW_IMMUNE);
}
```

此方法是免疫视觉特效的守卫检查。逻辑为：实体存在 + 有 IMMUNE tag + 无 DONT_SHOW_IMMUNE tag → 显示免疫视觉。DONT_SHOW_IMMUNE 的存在直接短路整个检查。

### GAME_TAG.cs — 枚举定义（行：1255）

```csharp
DONT_SHOW_IMMUNE,
```

注：DONT_SHOW_IMMUNE 在 GAME_TAG.cs 中未显写 `= 422`，其值为隐式枚举序号 422。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常显示免疫视觉（如实体有 IMMUNE tag） |
| 1 | 隐藏免疫视觉特效 |

客户端代码使用 `HasTag()` 检查（只关心 tag 是否存在），因此确定为布尔标记。dbf 无记录，值完全由运行时控制。

## dbf 数据

dbf 无记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMUNE | 240 | DONT_SHOW_IMMUNE 直接作用于 IMMUNE 的视觉表现，在 `ShouldShowImmuneVisuals()` 中并列检查 |
