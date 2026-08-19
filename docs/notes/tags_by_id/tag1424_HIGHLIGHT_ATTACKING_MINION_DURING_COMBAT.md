# HIGHLIGHT_ATTACKING_MINION_DURING_COMBAT (1424)

## 机制

此 tag 设置在 GameEntity 上，控制战斗阶段是否高亮显示正在攻击的随从。当对局实体携带此 tag 时，客户端在播放攻击动画时使用带高亮效果的版本（`AUTO_ATTACK_WITH_HIGHLIGHT`）替代标准攻击动画（`AUTO_ATTACK`）。

在 AttackSpellController 的 `GetSourceAttackSpell()` 方法中，先检查 GameEntity 是否有此 tag：若有，尝试获取 `AUTO_ATTACK_WITH_HIGHLIGHT` SpellType 的法术；若获取成功则使用带高亮版本，若获取失败则回退到标准攻击法术。

这是一个客户端视觉增强 tag。从代码中仅看到 SpellType 选择作用（高亮版 vs 标准版攻击法术），推测为纯视觉效果，不影响攻击的伤害或结算逻辑。

### 值的来源

CARD_TAG 中无记录（0 条）。此 tag 可能由游戏模式（MissionEntity 子类）在特定场景中设置，客户端仅消费不产生。

### 生命周期

对局初始化时设置。对局中不变（一个模式要么全程高亮攻击随从，要么不用）。客户端每次播放攻击动画时检查此 tag。

## 代码引用

### AttackSpellController.cs — `GetSourceAttackSpell()`（行：887-899）
```csharp
private Spell GetSourceAttackSpell(Card sourceCard, bool isSourceFriendly)
{
    Log.Gameplay.PrintDebug("AttackSpellController -- GetSourceAttackSpell", Array.Empty<object>());
    try
    {
        if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.HIGHLIGHT_ATTACKING_MINION_DURING_COMBAT))
        {
            Spell actorSpell = sourceCard.GetActorSpell(SpellType.AUTO_ATTACK_WITH_HIGHLIGHT, true);
            if (actorSpell != null)
            {
                return actorSpell;
            }
        }
        else
        {
```
检查 GameEntity 的 HasTag：若有此 tag 则尝试获取 `AUTO_ATTACK_WITH_HIGHLIGHT` 法术，获取成功则使用高亮版；否则走 else 分支使用标准版。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| (无直接关联 tag) | — | 在客户端代码中未找到与此 tag 直接协同使用的其他 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或未设置 | 使用标准攻击动画 |
| 1 | 使用带高亮效果的攻击动画 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 哪些游戏模式设置此 tag | 客户端仅 HasTag 消费，无设置逻辑 | 推测战棋或某些 PvE 模式使用 |
| 2 | `AUTO_ATTACK_WITH_HIGHLIGHT` 与标准版的视觉差异 | 仅为 SpellType 枚举选择，无动画定义代码 | 高亮可能指随从发光、描边或其他视觉突出效果 |
