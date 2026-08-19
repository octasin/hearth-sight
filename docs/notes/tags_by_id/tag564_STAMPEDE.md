# STAMPEDE (564)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

STAMPEDE 是一个纯视觉标记 tag，用于控制英雄卡牌的"stampede"法术特效的显示。当实体获得此 tag 时，客户端在英雄卡牌上切换 STAMPEDE 法术动画；失去时关闭该动画。从客户端代码观察，无任何游戏逻辑关联——写入由服务端控制，客户端仅响应 tag 变更事件来驱动视觉层。

dbf 无记录——纯运行时 tag。

## 代码引用

### Player.cs — OnTagChanged 视觉特效（行 1226-1240）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/Player.cs
else if (tag <= GAME_TAG.STAMPEDE)              // line 1226
{
    if (tag == GAME_TAG.DEATH_KNIGHT)            // line 1228
    {
        Card heroCard3 = this.GetHeroCard();
        this.ToggleActorSpellOnCard(heroCard3, change, SpellType.DEATH_KNIGHT);
        return;
    }
    if (tag != GAME_TAG.STAMPEDE)                // line 1234
    {
        return;
    }
    Card heroCard4 = this.GetHeroCard();
    this.ToggleActorSpellOnCard(heroCard4, change, SpellType.STAMPEDE);
    return;
}
```

**消费模式**：`tag == GAME_TAG.STAMPEDE` 枚举比较后调用 `ToggleActorSpellOnCard` 切换英雄卡牌法术特效。这是 enum_only 消费代码——仅做标识比较，不调用 HasTag/GetTag/SetTag。

### GAME_TAG.cs — 枚举定义（行 1325）

```csharp
STAMPEDE = 564,
```

## 值语义

从代码推断为布尔语义：
- **存在/变化** → 触发 `SpellType.STAMPEDE` 法术动画在英雄卡牌上
- **不存在** → 无该法术动画

## 关联 tag

同一 `OnTagChanged` 代码块中的相邻视觉特效 tag：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEATH_KNIGHT | 554 | 同一 `tag <= STAMPEDE` 分支，用于 DEATH_KNIGHT 英雄皮肤特效 |
| EMBRACE_THE_SHADOW | 442 | 同级 OnTagChanged switch 的另一分支，同类英雄特效 tag |
