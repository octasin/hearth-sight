# ELITE (114)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` → 6829 records | `_query_card_tag.py` → 6829 cards
> 🔵 客户端可验证（HasTag/GetTag 存在）

## 机制

ELITE 是一个布尔标记 tag，标识一个实体是否为"精英"随从。在炉石中，精英随从通常对应传说稀有度的卡牌，其卡牌边框带有特殊装饰。

客户端通过此 tag 做三件事：
1. **判断精英身份**：`EntityBase.IsElite()` 检查 `GetTag(ELITE) > 0`，供其他系统查询实体是否为精英
2. **视觉更新**：当 ELITE tag 变化时，Card.cs 调用 `UpdateMeshComponents()` 更新卡牌模型的网格组件——切换精英边框的显示
3. **状态法术重算**：Entity.cs 中，当 ELITE tag 变化时触发 `ShouldRestartStateSpellsOnChangeEntity`，重新计算实体的状态法术效果
4. **回放追踪**：RewindGameSpellController 将 ELITE 列入受追踪的关键词 tag 列表，用于游戏回放时的法术重放

写入由服务端控制——服务端根据卡牌定义写入 ELITE 值，客户端只读取和使用。

## 代码引用

### EntityBase.cs — IsElite() 判断方法（行 488-491）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/EntityBase.cs
public bool IsElite()
{
    return this.GetTag(GAME_TAG.ELITE) > 0;        // line 490
}
```

**消费模式**：`GetTag` — 读取 tag 值，> 0 即为精英。所有需要判断精英身份的地方都调用此方法。

### Entity.cs — tag 变化时重算状态法术（行 117-120）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/Entity.cs
private bool ShouldRestartStateSpellsOnChangeEntity(Network.HistChangeEntity changeEntity)
{
    return (GameState.Get() != null &&
        GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_COIN_ON_ENEMY_MINIONS) &&
        !this.IsControlledByFriendlySidePlayer() && base.IsMinion() &&
        base.GetZone() == TAG_ZONE.PLAY) ||
        this.IsTagChanged(changeEntity, GAME_TAG.ELITE);   // line 119
}
```

**消费模式**：`IsTagChanged` — 检查 ELITE tag 是否在本次变更中。如果是，需要重启状态法术（精英边框的视觉法术效果）。

### Card.cs — 精英边框视觉更新（行 3000-3023）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/Card.cs
if (tag <= GAME_TAG.ELITE)                               // line 3000
{
    if (tag <= GAME_TAG.TRIGGER_VISUAL)
    {
        // ... other tag comparisons ...
    }
    else if (tag != GAME_TAG.EXHAUSTED)
    {
        if (tag != GAME_TAG.ELITE)                       // line 3015
        {
            goto IL_A24;
        }
        if (this.m_actor != null)
        {
            this.m_actor.UpdateMeshComponents();         // line 3021
            goto IL_A24;
        }
        goto IL_A24;
    }
    else  // EXHAUSTED
    {
        if (this.m_actor != null)
        {
            this.m_actor.UpdateTitanComponents();
            goto IL_A24;
        }
        goto IL_A24;
    }
}
```

**消费模式**：`tag == GAME_TAG.ELITE` 枚举比较 — 在 TagVisualConfiguration 处理流程中，ELITE 的变化触发 `UpdateMeshComponents()`，更新卡牌模型的精英边框网格。

### RewindGameSpellController.cs — 回放关键词追踪（行 209）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/RewindGameSpellController.cs
GAME_TAG[] array = new GAME_TAG[]
{
    GAME_TAG.DEATHRATTLE,
    // ... 其他关键词 ...
    GAME_TAG.ELITE,                                      // line 209
    GAME_TAG.STEALTH,
    // ... 更多关键词 ...
};
```

**消费模式**：ELITE 被列入回放法术控制器追踪的关键词 tag 数组，用于在游戏回放/倒带时正确重现精英随从的法术效果。

### GAME_TAG.cs — 枚举定义

```csharp
ELITE = 114,
```

## 值语义

| 维度 | 说明 |
|------|------|
| 类型 | int（布尔语义） |
| 值域 | 0（非精英）/ 1（精英） |
| 证据 | CARD_TAG 6829 条记录全部为 0 或 1；EntityBase.IsElite() 用 `> 0` 判断；TagVisualConfiguration 用 `!=` / `==` 比较 |
| 写入方 | 服务端——根据卡牌定义中的 ELITE 字段写入。客户端未发现 SetTag 调用 |

## dbf 数据

| 来源 | 记录数 | 值分布 |
|------|--------|--------|
| CARD_TAG | 6829 | 0: 3426, 1: 3403 |

6829 张卡牌有 ELITE 的 CARD_TAG 记录，约一半为 1（精英）。卡牌是否精英由策划在卡牌定义中静态配置，非运行时计算。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXHAUSTED | — | Card.cs 中与 ELITE 在同一 `tag <= ELITE` 分支下的相邻 tag，用于泰坦随从组件更新（UpdateTitanComponents vs UpdateMeshComponents） |
| TRIGGER_VISUAL | — | Card.cs 中与 ELITE 在同一比较链中，用于触发视觉特效 |
| RARITY | 203 | 卡牌稀有度 tag。ELITE 与 RARITY=LEGENDARY 高度相关，但非完全等同——传说卡牌通常是精英，但存在例外（从 IsElite() 方法只看 ELITE 值而非 RARITY 推断） |
