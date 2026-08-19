# CARD_TARGET (267)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

CARD_TARGET 是挂在实体上的引用 tag，值为目标实体的 Entity ID。当卡牌的效果指向某个特定目标时（如法术的指定目标、随从的攻击目标），存储目标的 entity ID。

客户端代码中仅有一处引用：`Misdirection.cs` 的 `GetHistoricalTarget()` 方法。误导（Misdirection）是猎人的奥秘——当对手攻击你的英雄时，改为攻击另一个随机角色。在结算动画中，需要获取攻击者"原本的目标"以展示误导前后的攻击目标变化，通过 `GetTag(GAME_TAG.CARD_TARGET)` 获取原目标实体的 entity ID。

写入方未在客户端代码中——tag 值由服务端在卡牌效果结算时写入。

### 值的来源

服务端写入。当卡牌效果指定目标时，服务端将目标实体的 entity ID 写入 CARD_TARGET。

### 生命周期

随单次卡牌效果结算写入，读取后即完成使命。并非持续跟踪的 tag——仅在特定效果结算期间有值。

## 代码引用

### Misdirection.cs — `GetHistoricalTarget()`（行：45）

```csharp
GameState gameState = GameState.Get();
GameEntity gameEntity = gameState.GetGameEntity();
Entity entity = gameState.GetEntity(gameEntity.GetTag(GAME_TAG.PROPOSED_DEFENDER));
if (entity != null)
{
    this.m_InitialTargetCard = entity.GetCard();
    return;
}
Entity entity2 = gameState.GetEntity(this.m_AttackingEntityCard.GetEntity().GetTag(GAME_TAG.CARD_TARGET));
if (entity2 != null)
{
    this.m_InitialTargetCard = entity2.GetCard();
    return;
}
this.m_InitialTargetCard = targets[2].GetComponent<Card>();
```

误导奥秘的动画目标获取有三层 fallback：(1) 先尝试从 GameEntity 读取 PROPOSED_DEFENDER（服务端推荐的防御者）；(2) 若为空，通过攻击实体的 CARD_TARGET 获取其原本的攻击目标；(3) 若仍为空，使用动画 targets 列表中的第三个目标。CARD_TARGET 在此处代表"攻击者原本指定要攻击的目标"。

## dbf 数据

无 dbf 记录——CARD_TARGET 是纯运行时 tag，值在对局中动态设置。

## 值语义

**类型**：整数引用（Entity ID）。存储目标实体的 ID，可通过 `GameState.GetEntity(id)` 反查实体。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROPOSED_DEFENDER | 1005 | 同方法中的第一优先级 fallback——服务端推荐的防御目标，优先于 CARD_TARGET |
| PROPOSED_ATTACKER | 不详 | 同域——攻击者端的目标标记（推测） |
