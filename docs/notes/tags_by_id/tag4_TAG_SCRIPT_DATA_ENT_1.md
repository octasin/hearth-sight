# TAG_SCRIPT_DATA_ENT_1 (4)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 12 files, 17 call sites
> `_query_dbf_tag.py` → 109 records (CARD_TAG) | `_query_card_tag.py` → 109 cards
> depth: deep

## 机制

存储一个实体 ID（entity ID）整数引用，指向对局中的另一个实体。被调用的代码通过 `GetTag(TAG_SCRIPT_DATA_ENT_1)` 取出该 ID，再通过 `GameState.Get().GetEntity(tag)` 查找对应的实体对象，获取其 Card、Actor、名称等信息。

典型使用场景：
- **任务奖励**：任务卡记录奖励随从的实体 ID，用于后续 UI 展示。
- **卡牌变形/交换**：Demonic Project 等变形类法术通过此 tag 交换双方实体的 Actor。
- **Boss / 冒险实体追踪**：多个 Tavern Brawl 和冒险模式通过此 tag 跟踪 boss 卡、特殊随从、关键物件（如 Mediva、炼药锅）的实体，用于语音触发、特殊动画、状态检测。
- **卡牌文本引用**：部分卡牌的描述文本需要嵌入另一个实体的名称，此 tag 指定要引用的实体。

通常与 `TAG_SCRIPT_DATA_NUM_1`（存储对应卡牌的 DBID）和 `TAG_SCRIPT_DATA_ENT_2` / `TAG_SCRIPT_DATA_NUM_2`（对方玩家的对应数据）配套使用。

### 值的来源

值的来源分两层：

1. **dbf 静态预设**：109 张卡牌在 `CARD_TAG` 中预设了此 tag 的值（如 `cardId=78398, tagValue=5`）。这些是 dbf 层面的初始值，isReferenceTag 均为 0——值本身是普通整数，不引用其他卡牌。

2. **运行时 power 脚本**：对局中 power 脚本通过 `FULL_ENTITY` 或 `TAG_CHANGE` 消息动态写入/覆盖此 tag 的值。客户端代码中均为 GetTag 读取，未见 SetTag 写入——写入方在服务端。

### 生命周期

初始值来自 dbf 静态配置（109 张卡牌有预设值）。对局中 power 脚本可动态写入新值（例如：打出任务卡时记录奖励实体 ID）。写入后通常不再变化，整个对局期间持续可读。消费端（法术特效、文本构建、Boss 行为）在对局中根据需要读取。客户端代码中只有 GetTag 调用，无 SetTag——值由服务端控制。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，共找到 12 个文件有 `TAG_SCRIPT_DATA_ENT_1` 的消费代码（均为 GetTag 调用，不含 GAME_TAG.cs 的 enum 定义）。

### GAME_TAG.cs — 枚举定义（行：9）
```csharp
TAG_SCRIPT_DATA_ENT_1 = 4,
```

### Card.cs — `UpdateRewardActor()`（行：6683）

任务卡更新奖励随从的 Actor。

```csharp
public void UpdateRewardActor()
{
    if (this.m_questRewardActor == null || this.m_questRewardChanged)
    {
        if (this.m_questRewardActor != null)
        {
            this.m_questRewardActor.Destroy();
        }
        GameState gameState = GameState.Get();
        Entity entity = (gameState != null) ? gameState.GetEntity(this.GetEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_1)) : null;
        string text = null;
        if (entity == null)
        {
            text = QuestController.GetRewardCardIDFromQuestCardID(this.GetEntity());
            if (string.IsNullOrEmpty(text))
            {
                Debug.LogWarning("[UpdateRewardActor] - rewardEnt is null and no backup QUEST_REWARD_DBID");
                return;
            }
        }
```

TAG_SCRIPT_DATA_ENT_1 存储任务奖励随从的实体 ID，取到后用于构建显示 Actor。如果取不到，有 fallback 逻辑走 `GetRewardCardIDFromQuestCardID`。

### DemonicProjectPlaySpell.cs — 变形交换法术特效（行：102, 157, 188, 242, 303, 307）

Demonic Project 法术特效中，TAG_SCRIPT_DATA_ENT_1 和 TAG_SCRIPT_DATA_ENT_2 分别代表双方玩家被交换的实体。共 6 处 GetTag 调用。

**`LoadAssets()`（行：102）** — 根据 ENT_1 + NUM_1 加载新 Actor：
```csharp
private IEnumerator LoadAssets()
{
    Entity entity = base.GetSourceCard().GetEntity();
    this.LoadActor(GAME_TAG.TAG_SCRIPT_DATA_ENT_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_1, entity.IsControlledByFriendlySidePlayer());
    this.LoadActor(GAME_TAG.TAG_SCRIPT_DATA_ENT_2, GAME_TAG.TAG_SCRIPT_DATA_NUM_2, !entity.IsControlledByFriendlySidePlayer());
    ...
}
```

**`MoveOldCards()`（行：157）** — 移动旧卡牌 Actor：
```csharp
private IEnumerator MoveOldCards()
{
    this.MoveOldCard(GAME_TAG.TAG_SCRIPT_DATA_ENT_1);
    this.MoveOldCard(GAME_TAG.TAG_SCRIPT_DATA_ENT_2);
    ...
}
```

**`MoveOldCard()`（行：188）** — 决定移动到己方还是对方骨骼位：
```csharp
private void MoveOldCard(GAME_TAG tag)
{
    Entity entity = base.GetSourceCard().GetEntity();
    if (!entity.HasTag(tag))
    {
        return;
    }
    this.m_numOldActorsInMoving++;
    Entity entity2 = GameState.Get().GetEntity(entity.GetTag(tag));
    ...
    string text;
    if (tag == GAME_TAG.TAG_SCRIPT_DATA_ENT_1)
    {
        text = (entity.IsControlledByFriendlySidePlayer() ? this.m_FriendlyBoneName : this.m_OpponentBoneName);
    }
    else
    {
        text = (entity.IsControlledByFriendlySidePlayer() ? this.m_OpponentBoneName : this.m_FriendlyBoneName);
    }
    ...
}
```

**`PlayTransformFX()`（行：242）** — 在双方实体上播放变形特效：
```csharp
private IEnumerator PlayTransformFX()
{
    this.ActivateTransformSpell(GAME_TAG.TAG_SCRIPT_DATA_ENT_1);
    this.ActivateTransformSpell(GAME_TAG.TAG_SCRIPT_DATA_ENT_2);
    ...
}
```

**`ShowNewCard()`（行：303, 307）** — 根据己/对方控制权决定 ENT_1 / ENT_2 的映射方向：
```csharp
private void ShowNewCard(Player.Side side)
{
    ...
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
    ...
}
```

### SpellAbsorbCardTextBuilder.cs — `GetReferrencedSpellText()`（行：74）

Spell Absorb 的卡牌文本构建：从 ENT_1 获取被吸收法术的实体，将其名称嵌入描述文本。

```csharp
private string GetReferrencedSpellText(string alternateText, Entity entity)
{
    Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_1));
    if (entity2 == null || !entity2.HasValidDisplayName())
    {
        return alternateText;
    }
    string text = string.Format(alternateText, entity2.GetName());
    return TextUtils.TransformCardText(entity, text);
}
```

### DrustvarHorrorTargetingTextBuilder.cs — `GetTargetingArrowText()`（行：14）

Drustvar Horror 的指向箭头文本：从 ENT_1 获取目标实体名称，格式化到箭头文本中。

```csharp
public override string GetTargetingArrowText(Entity entity)
{
    CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(entity.GetCardId());
    if (cardRecord == null || cardRecord.TargetArrowText == null)
    {
        return string.Empty;
    }
    Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_1));
    if (entity2 == null || !entity2.HasValidDisplayName())
    {
        return string.Empty;
    }
    string text = string.Format(cardRecord.TargetArrowText, entity2.GetName());
    return TextUtils.TransformCardText(entity, text);
}
```

### TheDarknessCandleSpawnToDeckSpell.cs — `OnAction()`（行：10）

"The Darkness" 蜡烛法术：读取蜡烛实体引用，将其设为法术的 source。

```csharp
protected override void OnAction(SpellStateType prevStateType)
{
    Card card = base.GetSourceCard();
    int tag = card.GetEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_1);
    Entity entity = GameState.Get().GetEntity(tag);
    if (entity != null)
    {
        card = entity.GetCard();
    }
    this.SetSource(card.gameObject);
    card.GetActorSpell(SpellType.BATTLECRY, true).ActivateState(SpellStateType.ACTION);
    base.OnAction(prevStateType);
}
```

### Boss / 冒险实体追踪（6 个文件，相同模式）

以下文件均使用完全相同的模式：从 GameEntity 读取 TAG_SCRIPT_DATA_ENT_1 获取实体 ID，查到实体后缓存其 Card 引用，用于后续语音触发、状态检测或特殊动画。均只有 GetTag 调用，由服务端 power 脚本写入。

| 文件 | 方法 | 行号 | 存储的实体 |
|------|------|------|-----------|
| TB_HeadlessHorseman.cs | `GetHorsemanHead()` | 29 | 无头骑士的头部随从 |
| TB_Firefest3.cs | `GetHorsemanHead()` | 17 | Firefest boss 头部 |
| TB_100th.cs | `GetMedivaActor()` | 37 | Mediva 实体 |
| TB12_PartyPortals.cs | `GetMediva()` | 11 | Mediva 实体 |
| TB11_CoOpv3.cs | `SetUpBossCard()` | 13 | Boss 卡牌 |
| TB02_CoOp.cs | `SetUpBossCard()` | 12 | Boss 卡牌 |

典型模式（以 TB_HeadlessHorseman.cs 行：29 为例）：
```csharp
private void GetHorsemanHead()
{
    this.isHeadInPlay = false;
    int tag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_1);
    if (tag == 0)
    {
        return;
    }
    Entity entity = GameState.Get().GetEntity(tag);
    if (entity != null)
    {
        this.isHeadInPlay = (entity.GetZone() == TAG_ZONE.PLAY);
    }
    ...
}
```

### LOE09_LordSlitherspear.cs — `HandleStartOfTurnWithTiming()`（行：95）

LOE 冒险第九关，跟踪炼药锅实体。

```csharp
protected override IEnumerator HandleStartOfTurnWithTiming(int turn)
{
    if (this.m_finley_saved)
    {
        yield break;
    }
    if (this.m_cauldronCard == null)
    {
        int tag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_1);
        Entity entity = GameState.Get().GetEntity(tag);
        if (entity != null)
        {
            this.m_cauldronCard = entity.GetCard();
        }
    }
    ...
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 配套数值 tag，存储对应实体的卡牌 DBID |
| TAG_SCRIPT_DATA_ENT_2 | 5 | 第二实体引用（通常为对方玩家对应的实体） |
| TAG_SCRIPT_DATA_NUM_2 | 3 | TAG_SCRIPT_DATA_ENT_2 的配套 DBID |

## 值语义

**类型**：数值（int，存储 entity ID）

| 值 | 含义 |
|----|------|
| 0 | 未设置 / 无引用实体 |
| > 0 | 指向对局中某个实体的 ID，通过 `GameState.Get().GetEntity(id)` 查找 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 109 | 109 张卡牌有预设值，isReferenceTag 均为 0 |

值分布：109 条记录对应 97 个不同值（部分值出现多次，如 94128 出现 4 次、90977/91028/91704/91711/91719/91726 各出现 2 次，其余值各出现 1 次）。值范围从 5 到 96895，均为正整数 entity ID。这些是 dbf 静态预设的初始值；对局中 power 脚本可动态覆盖。
