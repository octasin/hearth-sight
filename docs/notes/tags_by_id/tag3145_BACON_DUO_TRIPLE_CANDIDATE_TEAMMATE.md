# BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE (3145)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 标记 Battlegrounds Duos（双打）模式中的队友随从处于"三连候选"状态——从名称推断。客户端读取此 tag 的唯一目的是**播放视觉特效**：当 entity 带有此 tag 时，`ChoiceCardMgr` 会激活 Spell `BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE` 的 birth 状态，向玩家提示队友的随从可以三连了。

此 tag 是一个纯视觉标记——不参与任何游戏逻辑判断，仅驱动 UI 层的 spell 状态。tag 的写入方（何时判定为三连候选、由什么触发写入）在客户端代码中不可见。

VFX 的激活受前置条件控制：只有当 Discover 来源实体（`m_sourceEntityId`）上没有 `BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX` tag 时，才会展示四类候选 VFX（包括此 tag）。来源实体的角色未在客户端代码中暴露——推测是发起 Discover 的 minion 或 player entity。

### 值的来源

值由服务端设置，客户端通过 tag change 处理机制消费。dbf 中无静态配置记录——纯运行时 tag。

### 生命周期

在 Discover 选择阶段（从所在方法 `ActivateChoiceCardStateSpells` 的调用上下文推断），entity 带有此 tag 时激活对应 spell。当 Discover 选项被清除时，`DeactivateChoiceCardStateSpells` 会释放此 spell。写入方不在客户端代码中——tag 何时被设置、对局中是否会被清除无法从客户端确认。

## 代码引用

### ChoiceCardMgr.cs — `ActivateChoiceCardStateSpells()`（行：1450-1512）

```csharp
private void ActivateChoiceCardStateSpells(Card card)
{
    // ... 前置 flag3 判断：若非源实体有 BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX 则跳过 ...
    bool flag3 = true;
    ChoiceCardMgr.ChoiceState choiceStateForPlayer = this.GetChoiceStateForPlayer(GameState.Get().GetFriendlyPlayerId());
    if (choiceStateForPlayer != null)
    {
        Entity entity2 = GameState.Get().GetEntity(choiceStateForPlayer.m_sourceEntityId);
        if (entity2 != null)
        {
            flag3 = !entity2.HasTag(GAME_TAG.BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX);
        }
    }
    if (flag3)
    {
        if (entity.HasTag(GAME_TAG.BACON_TRIPLE_CANDIDATE))
        {
            actor.ActivateSpellBirthState(SpellType.BACON_TRIPLE_CANDIDATE);
        }
        if (entity.HasTag(GAME_TAG.BACON_PAIR_CANDIDATE))
        {
            actor.ActivateSpellBirthState(SpellType.BACON_PAIR_CANDIDATE);
        }
        if (entity.HasTag(GAME_TAG.BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE))
        {
            actor.ActivateSpellBirthState(SpellType.BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE);
        }
        if (entity.HasTag(GAME_TAG.BACON_DUO_PAIR_CANDIDATE_TEAMMATE))
        {
            actor.ActivateSpellBirthState(SpellType.BACON_DUO_PAIR_CANDIDATE_TEAMMATE);
        }
    }
}
```

在 Discover 界面渲染候选随从时，依次检查四个候选标记 tag。本 tag 排第三位。`flag3` 前置条件：当 Discover 的 `m_sourceEntityId` 持有 `BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX` 时，跳过全部四类候选 VFX。

### ChoiceCardMgr.cs — `DeactivateChoiceCardStateSpells()`（行：1517-1537）

```csharp
private void DeactivateChoiceCardStateSpells(Card card)
{
    Actor actor = card.GetActor();
    if (actor != null)
    {
        if (actor.UseCoinManaGemForChoiceCard())
        {
            actor.ReleaseSpell(SpellType.COIN_MANA_GEM);
        }
        if (actor.UseTechLevelManaGem(false))
        {
            actor.ReleaseTechLevelSpells();
        }
        actor.ReleaseSpell(SpellType.BACON_TRIPLE_CANDIDATE);
        actor.ReleaseSpell(SpellType.BACON_PAIR_CANDIDATE);
        actor.ReleaseSpell(SpellType.BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE);
        actor.ReleaseSpell(SpellType.BACON_DUO_PAIR_CANDIDATE_TEAMMATE);
        actor.ReleaseSpell(SpellType.TEAMMATE_PING);
        actor.ReleaseSpell(SpellType.TEAMMATE_PING_WHEEL);
    }
}
```

Discover 选项被清除时，无条件释放全部四类候选 spell（不检查 flag3），包括此 tag 对应的 spell。这确保了 VFX 在选择完成后被清理。

### GAME_TAG.cs — 枚举定义（行：1699）

```csharp
BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE = 3145,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRIPLE_CANDIDATE | 1460 | 同一代码块，自身的（非双打）三连候选标记 |
| BACON_PAIR_CANDIDATE | 3031 | 同一代码块，自身的（非双打）对子候选标记 |
| BACON_DUO_PAIR_CANDIDATE_TEAMMATE | 3146 | 同一代码块，队友的对子候选标记，对称的 duo 通知 |
| BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX | 3661 | 前置条件 tag，控制是否显示四类候选 VFX |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 当前实体不是队友三连候选，不显示对应 VFX |
| 1 | 当前实体是队友三连候选，显示 `BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE` spell 动画 |
