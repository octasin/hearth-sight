# LINKED_ENTITY (262)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 6 files, 11 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

LINKED_ENTITY 是一个引用型 tag——其值指向另一个实体的 Entity ID，用于在两个实体之间建立关联。这是炉石客户端中实体关联机制的核心 tag。

最关键的消费在 `Player.GetStartingHero()`——通过 `while (entity.HasTag(GAME_TAG.LINKED_ENTITY))` 循环追踪关联链，获取最终的目标英雄。例如英雄卡牌替换英雄后，旧英雄的 LINKED_ENTITY 指向新英雄实体，这样系统查询"起始英雄"时能沿着链找到当前英雄。

Entity 类在两个入口处理 LINKED_ENTITY 的变化：(1) `OnTagChanged` 中当 tag 为 LINKED_ENTITY 时调用 `SetRealTimeLinkedEntityId(change.Value)`；(2) `OnFullEntity` 中同样检查 LINKED_ENTITY 并更新实时关联 ID。这确保了关联信息能实时同步。

Card 类使用 LINKED_ENTITY 判断是否激活特殊召唤特效——如果实体有 LINKED_ENTITY 且存在自定义召唤特效，则触发 `ActivateMinionSpawnEffects()`。此外，当卡牌离开区域时，如果相邻卡牌的 LINKED_ENTITY 指向当前卡牌且有自定义特效，则先停用当前卡牌的特效再播放。

### 值的来源

纯运行时 tag（dbf 无记录）。由服务端在对局中写入——例如英雄牌替代英雄、某些 boss 机制的实体关联等场景。客户端代码中未展示 SetTag 路径。

### 生命周期

对局中由服务端写入（推测在实体关联关系建立时设置，如英雄替换、boss 阶段切换）。值可能在对局中变化（如英雄替换链增长）。

## 代码引用

### 实体关联追踪（Player.cs）

**GetStartingHero()** — 行：488-490
```csharp
while (entity.HasTag(GAME_TAG.LINKED_ENTITY))
{
    int tag = entity.GetTag(GAME_TAG.LINKED_ENTITY);
    Entity entity2 = GameState.Get().GetEntity(tag);
    if (entity2 == null || !entity2.IsHero())
    {
        Log.Gameplay.PrintError("...");
```

核心消费：沿 LINKED_ENTITY 链追踪起始英雄。循环读取 tag 值（目标 Entity ID），查找到目标实体。如果链断裂（目标无效或非英雄），记录错误日志。

### 变化响应（Entity.cs）

**OnTagChanged** — 行：196-200
```csharp
if (tag == GAME_TAG.LINKED_ENTITY)
{
    this.SetRealTimeLinkedEntityId(change.Value);
    return;
}
```

LINKED_ENTITY 变化时立即更新 `m_realTimeLinkedEntityId` 缓存。

**OnFullEntity** — 行：2879-2883
```csharp
if (name != GAME_TAG.LINKED_ENTITY)
{
    continue;
}
this.SetRealTimeLinkedEntityId(tag.Value);
```

完整实体加载时同样设置实时关联 ID。

**tag 比较链** — 行：2830
```csharp
if (name <= GAME_TAG.LINKED_ENTITY)
{
    if (name <= GAME_TAG.DIVINE_SHIELD)
    {
        if (name == GAME_TAG.PREMIUM)
```

在 OnFullEntity 的 tag 分派链中，LINKED_ENTITY 作为分支边界点之一。

### 卡牌特效触发（Card.cs）

**区域离开时关联特效处理** — 行：5944-5948
```csharp
if (!(card == this) && card.GetEntity().GetTag(GAME_TAG.LINKED_ENTITY) == this.m_entity.GetEntityId() && card.m_customSpawnSpellOverride != null)
{
    if (this.m_actor != null)
    {
        this.m_actor.DeactivateAllSpells();
```

当卡牌离开区域时，检查相邻卡牌的 LINKED_ENTITY 是否指向自己——如果是且有关联特效，则停用当前特效。

**召唤特效触发** — 行：7049-7053，7720-7724（两个位置，相同逻辑）
```csharp
if (this.m_entity.HasTag(GAME_TAG.LINKED_ENTITY))
{
    if (this.m_customSpawnSpellOverride != null)
    {
        this.ActivateMinionSpawnEffects();
```

如果实体有 LINKED_ENTITY 且存在自定义召唤特效，则激活随从的召唤特效。

### 冒险/Boss 专用（BRM17_ZombieNef.cs, NefarianSwapSpell.cs, ChoiceCardMgr.cs）

**BRM17_ZombieNef.cs** — 行：116
```csharp
int tag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.LINKED_ENTITY);
yield return base.HideRuneTrayAndLoanerBanner(tag);
```

黑石山 17 号 boss 战中，读取游戏实体的 LINKED_ENTITY 来获取关联的实体 ID，用于隐藏符文托盘。

**NefarianSwapSpell.cs** — 行：15-18
```csharp
int tag = this.m_oldHeroCard.GetEntity().GetTag(GAME_TAG.LINKED_ENTITY);
if (tag != 0)
{
    this.m_obsoleteHeroCard = GameState.Get().GetEntity(tag).GetCard();
}
```

奈法利安换英雄法术中，通过旧英雄的 LINKED_ENTITY 找到被替换的（已废弃的）英雄卡牌。

**ChoiceCardMgr.cs** — 行：788-792
```csharp
if (entity2.HasTag(GAME_TAG.LINKED_ENTITY))
{
    int realTimeLinkedEntityId = entity2.GetRealTimeLinkedEntityId();
    Entity entity3 = GameState.Get().GetEntity(realTimeLinkedEntityId);
```

选择卡牌管理器中，检查实体是否有关联实体，获取实时关联 ID。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DIVINE_SHIELD | 194 | Entity.OnFullEntity 的 tag 分派链中与 LINKED_ENTITY 同级比较 |
| PREMIUM | 12 | 同上 |
| IMMUNE | 240 | 同上 |
| POWERED_UP | 381 | OnFullEntity 中 LINKED_ENTITY 的上边界 |

## 值语义

**类型**：数值（引用）——值为目标实体的 Entity ID

dbf 无记录，值含义从代码推断：
- **0**：无关联实体（NefarianSwapSpell 中检查 `tag != 0` 说明 0 表示"无关联"）
- **非零**：目标实体的 Entity ID，可通过 `GameState.Get().GetEntity(tag)` 查找
