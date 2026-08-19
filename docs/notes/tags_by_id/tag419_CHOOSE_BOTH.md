# CHOOSE_BOTH (419)

## 机制

抉择两次——允许带有 CHOOSE_ONE (443) 的卡牌同时选择两个选项效果，而非仅选一个。此 tag 可挂载在 Player 实体上（全局效果，影响所有抉择牌）或具体卡牌实体上（仅影响该卡牌）。

### 触发位置

`Player.UpdateChooseBoth()` 是核心客户端方法，在以下时机被调用：
1. **OnFriendlyPlayerTagChanged** — CHOOSE_BOTH tag 变更时
2. **OnTurnChanged** — 回合切换时
3. **OnFriendlyOptionsReceived** — 收到抉择选项时
4. **OnFriendlyOptionsSent** — 发送抉择选项时
5. **OnFriendlyTurnStarted** — 友方回合开始时

### 判断逻辑

`UpdateChooseBoth(Card card)` 检查逻辑：
1. 实体必须具有 CHOOSE_ONE (443) tag
2. 实体自身或 Player 具有 CHOOSE_BOTH tag
3. 且 `GameState.IsValidOption(entity, null)` 返回 true

满足以上条件时激活 `SpellType.CHOOSE_BOTH` 的 birth 视觉效果（金色发光边框），否则播放 death 效果。

### 值的来源

运行时由效果设定。CARD_TAG 中无记录（0 条）——这是效果 tag，不属于卡牌 dbf 定义数据。

### 生命周期

- 设置时机：打出范达尔·鹿盔等效果卡牌后，Player 实体上 SET CHOOSE_BOTH=1
- 激活时机：持有一张 CHOOSE_ONE 卡牌时客户端检测到此 tag 并激活"可双选"视觉
- 清除时机：效果结束后重置

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
CHOOSE_BOTH = 419,
```

### Player.cs — tag 变更时触发 UpdateChooseBoth
```csharp
if (tag != GAME_TAG.CHOOSE_BOTH)
{
    return;
}
this.UpdateChooseBoth();
```

### Player.cs — 核心判断：决定是否显示双选视觉
```csharp
private void UpdateChooseBoth(Card card)
{
    if (card == null) return;
    if (!card.CanShowActorVisuals()) return;
    Entity entity = card.GetEntity();
    if (!entity.HasTag(GAME_TAG.CHOOSE_ONE)) return;
    Actor actor = card.GetActor();
    SpellType spellType = SpellType.CHOOSE_BOTH;
    if ((entity.HasTag(GAME_TAG.CHOOSE_BOTH) || base.HasTag(GAME_TAG.CHOOSE_BOTH)) 
        && GameState.Get().IsValidOption(entity, null))
    {
        SpellUtils.ActivateBirthIfNecessary(actor.GetSpell(spellType));
        return;
    }
    SpellUtils.ActivateDeathIfNecessary(actor.GetSpellIfLoaded(spellType));
}
```

### Player.cs — 多个触发点
```csharp
// OnTurnChanged
private void OnTurnChanged(int oldTurn, int newTurn, object userData)
{
    this.WipeZzzs();
    this.UpdateChooseBoth();
}

// OnFriendlyOptionsReceived
private void OnFriendlyOptionsReceived(object userData)
{
    this.UpdateChooseBoth();
}

// OnFriendlyTurnStarted
private void OnFriendlyTurnStarted(object userData)
{
    this.UpdateChooseBoth();
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CHOOSE_ONE | 443 | 抉择——CHOOSE_BOTH 的生效前置条件，实体必须同时有 CHOOSE_ONE 才显示双选视觉 |
| LOCK_AND_LOAD | 414 | 装弹——同一 OnFriendlyPlayerTagChanged 分支配中的相邻 tag |
| EMBRACE_THE_SHADOW | 420 | 暗影之拥——同一 tag 变更处理分支中的后续判断 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常抉择——只能选一个选项 |
| 1 | 抉择两次——可同时选择两个选项 |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | SET 端代码——哪个方法负责 SetTag(CHOOSE_BOTH, 1) 给 Player | 客户端仅查到 HasTag 查询端和 UI 响应 | Player.cs 的 OnFriendlyPlayerTagChanged 接收 tag 变更 |
