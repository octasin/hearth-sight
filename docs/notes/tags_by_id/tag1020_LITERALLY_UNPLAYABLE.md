# LITERALLY_UNPLAYABLE (1020)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` → 311 records (CARD_TAG.json) | `_query_card_tag.py` → 311 cards

## 机制

标记泰坦随从的某个技能在当前回合不可用。这是一个视觉和交互标记——已消耗或未激活的泰坦技能被标记为 LITERALLY_UNPLAYABLE，客户端据此调整 UI 呈现（显示锁定图标、视觉灰化、不计入可用技能数、不在 tooltip 中列出）。

客户端中有 4 个消费点，全部围绕泰坦子卡（subcard / subCardID）系统：

1. **Actor.cs**：泰坦子实体若拥有此 tag，播放 `UNPLAYABLE_VISUALS` 法术特效以显示灰化/锁定状态。
2. **Card.cs**（tooltip 构建）：泰坦 tooltip 中排除标记为此 tag 的子卡，使其不在 tooltip 卡片列表中显示。
3. **Entity.cs**（可用技能计数）：`GetUsableTitanAbilityCount()` 遍历子卡 ID，跳过拥有此 tag 的实体，只计可用的泰坦技能。
4. **TooltipPanelManager.cs**（锁定判断 + 面板锁定）：`IsLockedTitanAbility()` 方法通过 `HasTag(LITERALLY_UNPLAYABLE) && parent.HasTag(TITAN)` 双重判定识别锁定的泰坦技能；在渲染 tooltip 面板时调用 `SetLockVisibility()` 为锁定技能添加视觉锁定标记。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 311 条记录，全部值为 1。推测服务端在泰坦技能被使用后设置此 tag，客户端不写入。

### 生命周期

对局中由服务端在泰坦技能被使用后将对应子卡的此 tag 设为 1。客户端只读取，不写入。一回合内可能变化（使用技能后标记为不可用），也可能在回合结束时由服务端重置。

## 代码引用

### Actor.cs — `OnTagChanged()` 播放不可用视觉（行：5222-5231）
```csharp
if (entity.HasTag(GAME_TAG.LITERALLY_UNPLAYABLE))
{
    Spell spell = this.GetSpell(SpellType.UNPLAYABLE_VISUALS);
    if (spell != null)
    {
        SpellStateType activeState = spell.GetActiveState();
        if (activeState == SpellStateType.DEATH || activeState == SpellStateType.NONE)
        {
            spell.ActivateState(SpellStateType.BIRTH);
            return;
```
当泰坦子实体的 LITERALLY_UNPLAYABLE tag 被设置时，Actor 播放 UNPLAYABLE_VISUALS 法术特效。仅当该法术未处于激活状态（DEATH 或 NONE）时才触发 BIRTH 状态，避免重复播放。这段代码位于泰坦子实体的 tag 变化处理分支中——前置检查确保父实体为泰坦且在 PLAY 区域。

### Card.cs — 泰坦 tooltip 排除不可用技能（行：6409-6413）
```csharp
Entity entity2 = GameState.Get().GetEntity(subCardIDs[i]);
if (!entity2.HasTag(GAME_TAG.LITERALLY_UNPLAYABLE))
{
    int cardID = GameUtils.TranslateCardIdToDbId(entity2.GetCardId(), false);
    this.m_cardsInTooltip.AddCardsInTooltip(cardID);
}
```
构建泰坦 tooltip 时，遍历所有子卡 ID，仅将未标记 LITERALLY_UNPLAYABLE 的子卡加入 tooltip 卡片列表。已消耗的泰坦技能不会出现在 tooltip 中。

### Entity.cs — `GetUsableTitanAbilityCount()` 可用技能计数（行：3840-3846）
```csharp
foreach (int id in this.m_subCardIDs)
{
    if (!GameState.Get().GetEntity(id).HasTag(GAME_TAG.LITERALLY_UNPLAYABLE))
    {
        num++;
    }
}
return num;
```
遍历泰坦的所有子卡，统计未标记 LITERALLY_UNPLAYABLE 的子卡数量，返回为可用泰坦技能数。这个方法被 `HasUsableTitanAbilities()` 调用，用于判断泰坦是否还有可用的技能。

### TooltipPanelManager.cs — `IsLockedTitanAbility()` 锁定判定（行：1048-1062）
```csharp
private bool IsLockedTitanAbility(Entity entity)
{
    if (entity == null)
    {
        return false;
    }
    bool flag = entity.HasTag(GAME_TAG.LITERALLY_UNPLAYABLE);
    Entity parentEntity = entity.GetParentEntity();
    bool flag2 = false;
    if (parentEntity != null)
    {
        flag2 = parentEntity.HasTag(GAME_TAG.TITAN);
    }
    return flag && flag2;
}
```
通过双重判定确认一个实体是否为已锁定的泰坦技能：实体自身拥有 LITERALLY_UNPLAYABLE，且其父实体拥有 TITAN tag。两者同时满足才返回 true。

### TooltipPanelManager.cs — tooltip 面板锁定视觉（行：1690）
```csharp
this.SetupTooltipPanel(name, description)
    .SetLockVisibility(entity2.HasTag(GAME_TAG.LITERALLY_UNPLAYABLE));
```
在渲染泰坦技能 tooltip 面板时，根据 LITERALLY_UNPLAYABLE 设置锁定图标的可见性。

### GAME_TAG.cs — 枚举定义（行：1969）
```csharp
LITERALLY_UNPLAYABLE = 1020,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TITAN | — | 同一上下文：consumer 代码中 LITERALLY_UNPLAYABLE 仅对 TITAN 父实体的子卡生效；`IsLockedTitanAbility()` 要求两者同时满足 |
| UNPLAYABLE_VISUALS | 2798 | 相邻枚举定义（行 1971）；Actor 代码中 LITERALLY_UNPLAYABLE 触发后播放的 SpellType 对应此 tag 名 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 可用——泰坦技能可被选择和使用 |
| 1 | 不可用——泰坦技能已消耗或被锁定，显示灰化视觉，不计入可用技能数 |
