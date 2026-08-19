> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# MAIN_GALAKROND (1361)

## 机制

这是一个运行时 tag，存储在 Player 实体上，用于判断当前玩家是否以"主伽拉克隆"（Main Galakrond）身份进行游戏。从名称和代码上下文推断，此 tag 与酒馆战棋中的伽拉克隆英雄有关。

客户端唯一的消费点在 `SpawnMinionsToHandFromRitualSpell.GetOriginForTarget()` 中：该方法将 tag 的值（一个实体 ID）与玩家英雄的实体 ID 进行比较。如果两者相等，说明当前玩家是"主伽拉克隆"，随从生成动画的起始位置使用默认来源；否则使用特殊的仪式骨骼位置（FriendlyRitual 或 OpponentRitual）。

这个判断决定了卡牌生成动画的视觉起点——不同的英雄使用不同的动画起点。

### 值的来源

值的来源和写入方未在客户端代码中——客户端仅读取（GetTag）。推测由服务端在酒馆战棋对局中设置到 Player 实体上。dbf 中无此 tag 的记录（纯运行时 tag）。

### 生命周期

推测由服务端在对局初始化时设置（根据玩家选择的英雄是否为伽拉克隆），对局期间不变。客户端未发现 SetTag 写入调用，写入方由服务端控制。

## 代码引用

### SpawnMinionsToHandFromRitualSpell.cs — `GetOriginForTarget()`（行：12）
```csharp
protected override Vector3 GetOriginForTarget(int targetIndex = 0)
{
    Entity entity = base.GetSourceCard().GetEntity();
    Player controller = entity.GetController();
    if (controller.GetTag(GAME_TAG.MAIN_GALAKROND) == controller.GetHero().GetEntityId())
    {
        return base.GetOriginForTarget(targetIndex);
    }
    string name = (entity.GetControllerSide() == Player.Side.FRIENDLY) ? this.m_friendlyInvokeBoneName : this.m_opponentInvokeBoneName;
    return Board.Get().FindBone(name).position;
}
```
`SpawnMinionsToHandFromRitualSpell` 是一个从仪式生成随从到手中的法术特效。它读取施法者玩家的 MAIN_GALAKROND tag，如果该 tag 的值等于玩家英雄的实体 ID，则使用默认的生成动画起始位置（`base.GetOriginForTarget`）；否则使用特定的仪式骨骼位置作为动画起点。

## 关联 tag

无明确关联 tag。此 tag 在客户端代码中独立使用，仅与 SpawnMinionsToHandFromRitualSpell 法术特效相关。

## 值语义

**类型**：数值（实体 ID 引用）

| 值 | 含义 |
|----|------|
| N（与 Player 的英雄实体 ID 相同） | 当前玩家是"主伽拉克隆"，使用默认动画位置 |
| N（与 Player 的英雄实体 ID 不同）或其他 | 当前玩家不是"主伽拉克隆"，使用仪式动画位置 |

值语义基于代码行为推断——tag 值被用作与 `controller.GetHero().GetEntityId()` 的相等性比较。
