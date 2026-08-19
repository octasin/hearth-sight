# HERO_POWER_ENTITY (1646)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

存储英雄技能（hero power）实体的 entity ID，用于直接引用和查找英雄当前的英雄技能实体。

`PlayerLeaderboardPlayerOverlay.cs` 中有两个消费点，分别在 `WaitForPlayerHeroPowerToExist()` 和 `SetHeroPower()` 方法中：

1. 首先检查英雄实体是否拥有此 tag（`HasTag(GAME_TAG.HERO_POWER_ENTITY)`）
2. 如果有，读取此 tag 的整数值（`GetTag(GAME_TAG.HERO_POWER_ENTITY)`），将其作为 entity ID 传给 `GameState.Get().GetEntity()` 查找对应的英雄技能实体
3. 如果找不到实体（或 tag 不存在），则回退到使用 `player.GetHeroPower()` 获取默认英雄技能

`Entity.cs` 的 OnTagChanged 处理链中引用了此 tag，但在当前版本中该分支直接 fall through（无实际操作），仅仅作为 tag 变更处理流程中的枚举存在。

### 值的来源

此 tag 无 dbf 记录。推测由服务端在英雄选择或英雄技能变更时动态设置，值指向具体的英雄技能实体 ID。写入方未在客户端代码中。

### 生命周期

推测在英雄获得英雄技能时设置，英雄技能替换时可能更新。客户端仅读取。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `WaitForPlayerHeroPowerToExist()`（行：763-783）

```csharp
public IEnumerator WaitForPlayerHeroPowerToExist(global::Player player, global::Entity hero)
{
    while (player.GetHeroPower() == null)
    {
        yield return null;
    }
    global::Entity entity = null;
    if (hero != null && hero.HasTag(GAME_TAG.HERO_POWER_ENTITY))
    {
        entity = GameState.Get().GetEntity(hero.GetTag(GAME_TAG.HERO_POWER_ENTITY));
    }
    if (entity == null)
    {
        entity = player.GetHeroPower();
    }
    // ... 使用 entity 设置英雄技能显示
}
```

等待玩家英雄技能存在后，优先使用 HERO_POWER_ENTITY 引用的实体；若不存在则回退到 `player.GetHeroPower()`。

### PlayerLeaderboardPlayerOverlay.cs — `SetHeroPower()`（行：787-811）

```csharp
public void SetHeroPower(global::Entity hero)
{
    // ...
    global::Entity entity = null;
    if (hero.HasTag(GAME_TAG.HERO_POWER_ENTITY))
    {
        entity = GameState.Get().GetEntity(hero.GetTag(GAME_TAG.HERO_POWER_ENTITY));
    }
    if (entity != null)
    {
        // 使用 HERO_POWER_ENTITY 引用的实体设置显示
    }
}
```

与 `WaitForPlayerHeroPowerToExist()` 相同的模式：优先使用此 tag 引用实体。

### Entity.cs — OnTagChanged 处理链（行：944-960）

```csharp
else if (tag <= GAME_TAG.HERO_POWER_ENTITY)
{
    if (tag == GAME_TAG.DISPLAYED_CREATOR)
    {
        this.SetDisplayedCreatorName(change.newValue);
        return;
    }
    if (tag == GAME_TAG.CREATOR_DBID)
    {
        this.ResolveEnchantmentPortraitCardID(change.newValue);
        return;
    }
    if (tag != GAME_TAG.HERO_POWER_ENTITY)
    {
        return;
    }
}
```

HERO_POWER_ENTITY 出现在 OnTagChanged 的枚举链中，但在当前实现中该分支不执行任何操作（直接 fall through）。

### GAME_TAG.cs — 枚举定义（行：1173）

```csharp
HERO_POWER_ENTITY = 1646,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ADDITIONAL_HERO_POWER_ENTITY_1 | 4029 | 同系列——推测为额外英雄技能实体的引用 tag，模式类似 |

## 值语义

**类型**：数值（entity ID 引用）

| 值 | 含义 |
|----|------|
| 正整数 | 指向英雄技能实体的 entity ID |
| 0 / 未设置 | 无引用，使用默认英雄技能 |

dbf 无记录——推测为对局中服务端动态设置。
