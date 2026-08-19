# TAG_SCRIPT_DATA_ENT_2 (5)

## 机制

通用实体 ID 存储槽。power 脚本在运行时将某个实体的 ID 写入此 tag，后续代码通过读此 tag 取回实体引用。

最常见的用法是作为 `TAG_SCRIPT_DATA_ENT_1`（tag 4）的对位槽：ENT_1 存己方实体、ENT_2 存对方实体。具体谁算"己方"取决于施法者视角，`DemonicProjectPlaySpell.ShowNewCard()` 中会根据源卡的控制方交换 ENT_1/ENT_2 的角色。

非对称场景中也可独立使用：任务实体（`TB_Firefest2`、`TB_HeadlessHorseman`）用它存一个特定的随从 ID，用于后续语音/动画定位。酒馆战棋中，Battlegrounds Hero Buddy 用它控制大卡展示时的底部幽灵卡显隐。

### 值的来源

运行时由 power 脚本设置（`SetTag` / `TAG_SCRIPT_DATA_ENT_2`），通常发生在打出卡牌的 effect 阶段。不是 dbf 静态数据——`CARD_TAG.json` 中无卡牌预设此 tag。

### 生命周期

- 写入：随从入场/法术生效时，power 脚本将目标实体 ID 写入此 tag
- 读取：法术特效播放阶段（加载 actor、移动旧卡、播放变换特效、显示新卡）、任务实体语音触发时、BigCard 展示时
- 对局内可能变化，每次新法术/新阶段可覆盖

## 代码引用

### BigCard.cs — `SetupActor()` (行: 2024, 2037)

```csharp
// flag  = entity.IsBattlegroundHeroBuddy()
// flag2 = entity.IsCoinBasedHeroBuddy()
if (flag)
{
    if (!flag2)
    {
        // Dormant buddy: show bottom ghost card if TAG_SCRIPT_DATA_ENT_2 != 0
        GameObject gameObject2 = GameObjectUtils.FindChildBySubstring(actor.gameObject, "GhostedCard_Bottom");
        if (gameObject2 != null)
        {
            bool active = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_2) != 0;
            gameObject2.SetActive(active);
        }
        else
        {
            Debug.LogWarning("BigCard.SetupActor - Bottom ghost card is missing");
        }
    }
    else
    {
        // Coin-based (evolving) buddy: bottom ghost card always hidden
        GameObject gameObject3 = GameObjectUtils.FindChildBySubstring(actor.gameObject, "GhostedCard_Bottom");
        if (gameObject3 != null)
        {
            entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_2);
            gameObject3.SetActive(false);
        }
        // ... continues with BACON_PLAYER_NUM_HERO_BUDDIES_GAINED logic
    }
}
```

**说明**：Dormant 酒馆战棋伙伴展示大卡时，用此 tag 控制底部幽灵卡 `GhostedCard_Bottom` 是否显示。Coin-based（进化型）分支中的 `GetTag` 调用（行 2037）返回值被丢弃，属于死代码。

### DemonicProjectPlaySpell.cs — `LoadAssets()` (行: 103)

```csharp
private IEnumerator LoadAssets()
{
    Entity entity = base.GetSourceCard().GetEntity();
    this.LoadActor(GAME_TAG.TAG_SCRIPT_DATA_ENT_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_1, entity.IsControlledByFriendlySidePlayer());
    this.LoadActor(GAME_TAG.TAG_SCRIPT_DATA_ENT_2, GAME_TAG.TAG_SCRIPT_DATA_NUM_2, !entity.IsControlledByFriendlySidePlayer());
    // ...
}
```

**说明**：ENT_2 存对方实体的 ID，ENT_1 存己方实体。这里 `IsControlledByFriendlySidePlayer() == false` 用于加载对手侧的新 actor。

### DemonicProjectPlaySpell.cs — `LoadActor()` (行: 117-129)

```csharp
private void LoadActor(GAME_TAG tagDataEntity, GAME_TAG tagDataNum, bool friendly)
{
    Entity entity = base.GetSourceCard().GetEntity();
    if (!entity.HasTag(tagDataNum))
    {
        return;
    }
    this.m_numNewActorsInLoading++;
    EntityBase entity2 = GameState.Get().GetEntity(entity.GetTag(tagDataEntity));
    int tag = entity.GetTag(tagDataNum);
    TAG_PREMIUM tag_PREMIUM = (entity2.HasTag(GAME_TAG.PREMIUM) || entity.HasTag(GAME_TAG.PREMIUM)) ? TAG_PREMIUM.GOLDEN : TAG_PREMIUM.NORMAL;
    Player.Side playerSide = friendly ? Player.Side.FRIENDLY : Player.Side.OPPOSING;
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
    // ...
}
```

**说明**：`LoadActor` 是通用方法，`tagDataEntity` 参数传入 `TAG_SCRIPT_DATA_ENT_2` 时从中读取实体 ID，再用该实体创建新 actor。

### DemonicProjectPlaySpell.cs — `MoveOldCards()` (行: 158)

```csharp
private IEnumerator MoveOldCards()
{
    this.MoveOldCard(GAME_TAG.TAG_SCRIPT_DATA_ENT_1);
    this.MoveOldCard(GAME_TAG.TAG_SCRIPT_DATA_ENT_2);
    // ...
}
```

**说明**：将对手侧旧卡移出画面（与己方侧 ENT_1 配对使用）。

### DemonicProjectPlaySpell.cs — `PlayTransformFX()` (行: 243)

```csharp
private IEnumerator PlayTransformFX()
{
    this.ActivateTransformSpell(GAME_TAG.TAG_SCRIPT_DATA_ENT_1);
    this.ActivateTransformSpell(GAME_TAG.TAG_SCRIPT_DATA_ENT_2);
    // ...
}
```

**说明**：对对手侧实体播放变形特效。

### DemonicProjectPlaySpell.cs — `ShowNewCard()` (行: 303, 307)

```csharp
private void ShowNewCard(Player.Side side)
{
    Actor actor = this.m_newActors[side - Player.Side.FRIENDLY];
    if (actor == null)
    {
        return;
    }
    Entity entity = base.GetSourceCard().GetEntity();
    GAME_TAG enumTag;
    if (entity.IsControlledByFriendlySidePlayer())
    {
        enumTag = ((side == Player.Side.FRIENDLY) ? GAME_TAG.TAG_SCRIPT_DATA_ENT_1 : GAME_TAG.TAG_SCRIPT_DATA_ENT_2);
    }
    else
    {
        enumTag = ((side == Player.Side.FRIENDLY) ? GAME_TAG.TAG_SCRIPT_DATA_ENT_2 : GAME_TAG.TAG_SCRIPT_DATA_ENT_1);
    }
    Entity entity2 = GameState.Get().GetEntity(entity.GetTag(enumTag));
    TransformUtil.CopyWorld(actor.gameObject, entity2.GetCard().gameObject);
    entity2.GetCard().TransitionToZone(null, null);
    actor.Show();
}
```

**说明**：根据源卡的控制方，ENT_1 和 ENT_2 的角色会交换——己方控制时 ENT_2=对手侧，对手控制时 ENT_2=己方侧。然后用存储的实体 ID 获取目标卡，同步位置后显示新卡。

### InputManager.cs — `HandleClickOnCardInBattlefield()` (行: 3427)

```csharp
if (clickedEntity.IsHeroPower() || clickedEntity.IsGameModeButton() || (clickedEntity.IsCoinBasedHeroBuddy() && clickedEntity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_2) == 0))
{
    if (!clickedEntity.HasTag(GAME_TAG.HEROPOWER_UNLIMITED_USES))
    {
        clickedEntity.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 1);
    }
    this.PredictSpentMana(clickedEntity);
}
```

**说明**：点击 Coin-based Hero Buddy 时，如果 `TAG_SCRIPT_DATA_ENT_2 == 0`（无关联的底部进化卡），则像英雄技能一样将其 exhausted（消耗）。

### TB_Firefest2.cs — `GetRagnaros()` (行: 29)

```csharp
private void GetRagnaros()
{
    int tag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_2);
    Entity entity = GameState.Get().GetEntity(tag);
    if (entity != null)
    {
        this.ragnarosCard = entity.GetCard();
    }
    if (this.ragnarosCard != null)
    {
        this.ragnarosActor = this.ragnarosCard.GetActor();
    }
}
```

**说明**：任务实体 `TB_Firefest2`（火焰节乱斗）从 game entity 读取此 tag 获取 Ragnaros 的实体 ID，用于后续语音气泡/动画的目标 actor。

### TB_HeadlessHorseman.cs — `GetHorseman()` (行: 52)

```csharp
private void GetHorseman()
{
    int tag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_2);
    Entity entity = GameState.Get().GetEntity(tag);
    if (tag == 0)
    {
        return;
    }
    if (entity != null)
    {
        this.horsemanCard = entity.GetCard();
        this.isHorsemanInPlay = (entity.GetZone() == TAG_ZONE.PLAY);
    }
    if (this.horsemanCard != null)
    {
        this.horsemanActor = this.horsemanCard.GetActor();
    }
}
```

**说明**：任务实体 `TB_HeadlessHorseman`（无头骑士乱斗）从 game entity 读取此 tag 获取骑士的实体 ID，用于判断是否在场（`isHorsemanInPlay`）及语音气泡目标（与 ENT_1 存的 Head 实体配对使用，见 `GetHorsemanHead()` 行 29）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_ENT_1 | 4 | 配对使用：ENT_1 己方实体、ENT_2 对方实体。`ShowNewCard()` 中根据控制方交换角色 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 配对使用：存 ENT_1 对应实体的 card ID（`DemonicProjectPlaySpell.LoadActor()` 中用 NUM_1 查 ENT_1 的 def） |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 配对使用：存 ENT_2 对应实体的 card ID（`DemonicProjectPlaySpell.LoadActor()` 中用 NUM_2 查 ENT_2 的 def） |

## 值语义

**类型**：数值（存储实体 ID）

| 值 | 含义 |
|----|------|
| 0 | 无关联实体 |
| >0 | 目标实体的 entity ID |
