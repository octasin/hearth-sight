# TAG_SCRIPT_DATA_NUM_1 (2)

## 机制

通用编号数据槽位 1——`TAG_SCRIPT_DATA_NUM_*` 系列（NUM_1 到 NUM_6，共 6 个）的第一个槽位，也是整个系列中**消费最广泛**的 tag。CardTextBuilder 子类读取此 tag 的值，按各自的公式解读并格式化到卡牌文本中。

NUM_1 在客户端代码中有 47 个文件的 112 个调用点（GetTag + SetTag），是系列中引用最密集的。消费模式可以归纳为以下几大类：

1. **卡牌文本格式化**：最多的消费模式。各种 CardTextBuilder 子类读取 NUM_1 作为格式化参数（`$1`）、实体引用 ID、计数器的当前值、种族枚举等。对应的 builder 约 20 个。
2. **战棋系统读取与写入**：战棋随从画廊、排行榜面板、引导精灵（GuidePuck）等，从服务端获取数据后通过 SetTag 写入 NUM_1，再通过 GetTag 读取展示。写入集中在 `BattlegroundsMinionGalleryManager`、`PlayerLeaderboardPlayerOverlay`、`BattlegroundsGuidePuck`。
3. **佣兵（Mercenaries）系统**：`CollectionUtils` 在佣兵技能升级时比对和更新 NUM_1；`LettuceMissionEntity` 读取 NUM_1 用于任务阶段判定。
4. **法术效果与 UI**：`DemonicProjectPlaySpell`、`BaconBaubleUpbeatSpell`、`BaconTriggerProgressSpell` 等法术效果；`PlayerEnchantmentWidget`、`Banner`、`QuestProgressUI` 等 UI 面板。
5. **酒馆乱斗（Tavern Brawl）**：8 个 TB_* 文件读取 NUM_1 用于乱斗规则判定——计数器、Boss 选择、进度追踪等。
6. **旧系统**：`Card.cs` 中 3 处引用——行 3004 在 tag 变化处理中检查 NUM_1 以触发特定刷新逻辑；行 6810 和 6814 通过 `SetTag(NUM_1, tag.Value)` 将服务端传来的数据（tag name 2673/2571）写入任务奖励 actor。`ChargesCounter.cs`、`FB_Champs.cs`、`FB_ELObrawl.cs`、`KAR12_Portals.cs` 各有对 NUM_1 的读取。

同一个 tag ID 在不同卡牌/系统中可以是计数器、实体 ID、布尔标记、种族枚举、模板数值等。具体含义由使用该 tag 的 CardTextBuilder 子类或游戏系统决定。

### 值的来源

- **主要来源**：dbf（CARD_TAG 表）静态初始值。5547 条记录，是 CARD_TAG 表中记录最多的 tag 之一——绝大多数卡牌都有 NUM_1 值。此外还有 MYTHIC_ABILITY_SCALING_CARD_TAG 和 MYTHIC_EQUIPMENT_SCALING_DESTINATION_CARD_TAG 中的记录（佣兵神话缩放系统）。
- **客户端写入**（SetTag）：战棋系统（`BattlegroundsMinionGalleryManager`、`BattlegroundsGuidePuck`、`PlayerLeaderboardPlayerOverlay`）、`CollectionUtils` 佣兵升级、部分法术效果（`BaconBaubleUpbeatSpell`、`BaconTriggerProgressSpell`）、`Card.cs` 内部系统。
- **dbf 静态初始值**：5547 条记录，值范围 0 到 123743。值 0 有 123 条，大部分卡牌有 1-12 的小值（值 1=748, 2=800, 3=651, 4=654, 5=534, 6=293, 8=278, 10=336, 12=155, 15=112, 20=97）。极端大值（78003、108977、121758、123743 等）推测为 card DBID 引用。所有记录 isReferenceTag=0、isPowerKeywordTag=0。

### 生命周期

- **初始值**：来自 dbf CARD_TAG 表（5547 条静态记录）。值 0 仅 123 条，绝大多数卡牌有非零初始值。
- **对局中写入**：游戏系统通过 SetTag 写入新值。战棋画廊/排行榜/引导精灵从服务端接收数据后覆写；佣兵系统升级时 CollectionUtils 更新数值；部分法术效果临时写入。
- **展示时读取**：约 20 个 CardTextBuilder 子类在 BuildCardTextInHand/BuildCardTextInHistory/OnTagChange 中读取。
- **UI 面板读取**：Banner（任务进度 banner）、BattlegroundsGuidePuck（随从详情面板）、PlayerEnchantmentWidget（附魔显示）、QuestProgressUI（任务目标种族）等在 UI 刷新时读取。
- **TB 对局逻辑**：8 个 TB_* 文件在乱斗规则判定中读取——作为计数器、选择 ID、进度值等。
- **对局结束后**：值随实体销毁而消失（从游戏生命周期推断，客户端中无直接的 tag 销毁代码）。

## 代码引用

按消费模式组织，选取代表性代码片段。

### 模式一：模板参数格式化（`$1` 占位符）

#### ScriptDataNum1Num2CardTextBuilder.cs — 通用双值格式化（行 13-24, 67-82）
```csharp
public override string BuildCardTextInHand(Entity entity)
{
    string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
    string text = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString();
    string text2 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
    string text3 = TextUtils.TryFormat(rawCardTextInHand, new object[] { text, text2 });
    return TextUtils.TransformCardText(entity, text3);
}

public override void OnTagChange(Card card, TagDelta tagChange)
{
    GAME_TAG tag = (GAME_TAG)tagChange.tag;
    if (tag - GAME_TAG.TAG_SCRIPT_DATA_NUM_1 <= 1)
    {
        if (card != null && card.GetActor() != null)
        {
            card.GetActor().UpdateTextComponents();
            return;
        }
    }
    else { base.OnTagChange(card, tagChange); }
}
```
最通用的消费模式：将 NUM_1 和 NUM_2 作为两个参数格式化到卡牌模板文本中（`$1`, `$2`）。OnTagChange 通过 `tag - NUM_1 <= 1` 覆盖 ID 2（NUM_1）和 3（NUM_2），变化时刷新文本。

#### AlternateCardTextWitheScriptDataCardTextBuilder.cs — 6 值全量格式化（行 45-65, 100-122）
```csharp
private string SubstituteScriptDataNums(string rawText, Entity entity)
{
    return TextUtils.TryFormat(rawText, new object[]
    {
        "",  // $0 始终为空
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_1),  // $1
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_2),  // $2
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_3),  // $3
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_4),  // $4
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_5),  // $5
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_6)   // $6
    });
}

public override void OnTagChange(Card card, TagDelta tagChange)
{
    GAME_TAG tag = (GAME_TAG)tagChange.tag;
    if (tag <= GAME_TAG.POWERED_UP)
    {
        if (tag - GAME_TAG.TAG_SCRIPT_DATA_NUM_1 > 1 && tag != GAME_TAG.POWERED_UP)
        {
            goto IL_5C;
        }
    }
    else if (tag != GAME_TAG.USE_ALTERNATE_CARD_TEXT && tag != GAME_TAG.TAG_SCRIPT_DATA_NUM_3
        && tag - GAME_TAG.TAG_SCRIPT_DATA_NUM_4 > 2)
    {
        goto IL_5C;
    }
    // 刷新文本...
}
```
读取全部 6 个 NUM tag 作为模板参数。OnTagChange 复杂的条件判断覆盖 NUM_1~NUM_6 全部、POWERED_UP、USE_ALTERNATE_CARD_TEXT 的 tag 变化。

### 模式二：NUM_1 作为当前进度/计数器

#### GameplayStringTextBuilder.cs — 法术石升级进度（行 13-30）
```csharp
public override string BuildCardTextInHand(Entity entity)
{
    string text = base.BuildCardTextInHand(entity);
    int num = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) + 1;  // 0-based → 1-based
    int tag = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2);       // 最大等级
    if (num > tag) { num = tag; }
    // 用 num 查找 GameStrings 键替换 @ 占位符...
}
```
NUM_1 是 0-based 的当前升级进度（+1 转为 1-based），NUM_2 是最大等级。用于法术石等升级类卡牌。

#### GalakrondCounterCardTextBuilder.cs — 祈愿计数比较（行 13-19）
```csharp
string newValue = (entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2)
    - entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) == 1)
    ? GameStrings.Get("GALAKROND_ONCE")
    : GameStrings.Get("GALAKROND_TWICE");
```
伽拉克隆祈愿计数：`NUM_2 - NUM_1 == 1` 判定。NUM_1 和 NUM_2 成对的计数器（当前 vs 目标）。

### 模式三：NUM_1 作为实体 ID 引用

#### AltTextScriptDataNum1Num2EntityPowerCardTextBuilder.cs — 双实体引用（行 37-67）
```csharp
Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
Entity entity3 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2));
if (entity2 != null && entity3 != null)
{
    string text3 = entity2.GetCardTextBuilder().BuildCardTextInHand(entity2);
    string text4 = entity3.GetCardTextBuilder().BuildCardTextInHand(entity3);
    text2 = string.Format(text, text3, text4);
}
```
NUM_1 和 NUM_2 作为 entityId，通过 `GameState.Get().GetEntity()` 获取关联实体，构建关联实体的卡牌文本并嵌入当前卡牌描述。

### 模式四：NUM_1 作为枚举/种族引用

#### BGQuestCardTextBuilder.cs — 种族枚举强转（行 35-58）
```csharp
if (entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) != 0)
{
    text2 = BGQuestCardTextBuilder.GetRaceString(
        (TAG_RACE)entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1), tag);
}
if (entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2) != 0)
{
    text3 = BGQuestCardTextBuilder.GetRaceString(
        (TAG_RACE)entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2), tag);
}
```
战棋任务卡牌中，NUM_1 和 NUM_2 被强转为 `TAG_RACE` 枚举，用于展示任务所需种族名称。

#### ReferenceScriptDataNum1Class.cs — 职业名称引用（行 15, 50, 70-82）
```csharp
// BuildCardTextInHand(EntityDef)：
public override string BuildCardTextInHand(EntityDef entityDef)
{
    return TextUtils.TransformCardText(
        ReferenceScriptDataNum1Class.BuildFormattedText(
            entityDef.GetCardId(), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1)), null);
}

// BuildFormattedText：
private static string BuildFormattedText(string cardID, int classIndex)
{
    string alternateCardText = GetAlternateCardText(
        CardTextBuilder.GetRawCardTextInHand(cardID), classIndex != 0);
    string text = string.Empty;
    if (classIndex != 0)
    {
        text = GameStrings.GetClassName((TAG_CLASS)classIndex);
    }
    return TextUtils.TryFormat(alternateCardText, new object[] { text });
}

// OnTagChange 只监听 tag == 2 (NUM_1)：
public override void OnTagChange(Card card, TagDelta tagChange)
{
    if (tagChange.tag == 2) { /* refresh text */ }
}
```
NUM_1 的值被转换为 `TAG_CLASS` 枚举后，通过 `GameStrings.GetClassName()` 获取职业的本地化名称，替换到卡牌文本中。如果值为 0 则不展示职业名（`classIndex != 0` 判断）。OnTagChange 仅监听 tag 2（NUM_1）。

#### InvestigateCardTextBuilder.cs — 文本模板填充（行 49-65, 74-75）
```csharp
// GetPowersText 中，用 NUM_1 替换卡牌文本中的 @ 和 * 占位符：
text = text.Replace("@", this.ConvertNumber(entity.GetCardId(),
    entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1)));
text = text.Replace("*", this.ConvertNumberTwo(entity.GetCardId(),
    entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1)));

// MODULAR_ENTITY_PART_1 存在时同样用 NUM_1 替换其文本占位符：
text2 = text2.Replace("@", this.ConvertNumber(entityDef.GetCardId(),
    entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1)));
```
同一文件内多次读取 NUM_1，传入 ConvertNumber（值→文本映射）作为当前实体的数值参数，用于 `@` 和 `*` 占位符替换。

### 模式五：战棋系统写入（SetTag）

#### PlayerLeaderboardPlayerOverlay.cs — 排行榜饰品数据中转（行 1121-1143, 1147-1193）
```csharp
// UpdateTrinketTags: 服务端 SDN → SetTag 写入实体定义
this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1,
    this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1));
this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1,
    this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1));
this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1,
    this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1));

// InitTrinketActor: 创建饰品时初始化
EntityDef entityDef = fullDef.EntityDef.Clone();
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, trinketSDN1);
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, trinketSDN2);
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, trinketSDN3);
entityDef.SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, trinketAltText);
```
战棋排行榜的三种饰品（常规 1、常规 2、技能饰品）各有一组专用的 BACON_HERO_*_TRINKET_LEADERBOARD_SDN1 服务端 tag，客户端通过 SetTag 中转到 NUM_1 用于展示。

#### BattlegroundsMinionGalleryManager.cs — 战棋随从画廊覆写（行 965-986, 1020-1031）
```csharp
// 创建数据模型时覆写
cardDataModel.GameTagOverrides.Add(new GameTagValueDataModel
    { GameTag = GAME_TAG.TAG_SCRIPT_DATA_NUM_1, Value = value });
// ...
// 读取端比对是否需要更新
if (entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) != cardData.Sdn1
    || entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2) != cardData.Sdn2)
{
    this.m_serverMinionData[cardData.CardDBID] =
        new ServerMinionData(cardData.Sdn1, cardData.Sdn2, ...);
}
```
从服务端获取随从的实际 NUM_1/NUM_2 值，与实体定义比对后建立覆写缓存，用于随从画廊展示。

### 模式六：酒馆乱斗规则判定

TB 文件分散读取 NUM_1，用途多样。以下是 3 个代表性示例：

#### TB_Henchmania.cs — 玩家活跃状态（行 46-57）
```csharp
protected override IEnumerator HandleMissionEventWithTiming(int missionEvent)
{
    this.friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
    this.isPlayerActive = this.friendlySidePlayer.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
    // ...
    switch (missionEvent)
    {
    case 10:
        if (this.isPlayerActive == 1) { /* play boss selection dialog */ }
        break;
    }
}
```
NUM_1 作为玩家活跃状态布尔标记（`== 1` 表示该玩家在选择 Boss）。

#### TB_Carousel.cs — 玩家编号（行 11-22, 33-36）
```csharp
private IEnumerator ShowArrow()
{
    this.playerNum = this.friendlySidePlayer.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
    if (this.playerNum == 1)
        arrow = WidgetInstance.Create("CarouselAArrows.prefab:...", false);
    else
        arrow = WidgetInstance.Create("CarouselBArrows.prefab:...", false);
}
```
NUM_1 作为玩家编号（1 或 2），决定展示哪套箭头 UI。

#### TB_TrollsWeek1.cs — 播片控制（行 25-33）
```csharp
this.shouldShowIntro = this.friendlySidePlayer.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
if (this.shouldShowIntro == 1)
{
    yield return this.PlayBossLine(...);
}
```
NUM_1 作为布尔标记控制是否播放开场对话。

其他 TB 文件用法类似（均基于各自乱斗规则）：
- `TB_EVILBRM.cs`：Boss 选择和回合进度
- `TB_207.cs`：条件判断
- `TB_HeadlessRedux.cs`：进度追踪
- `TB_RandomDeckKeepWinnerDeck.cs`：套牌保留标记
- `TB_BaconShop.cs`：战棋商店阶段判定
- `TB_RoadToNR.cs`：乱斗进度值

### 模式七：法术效果

#### DemonicProjectPlaySpell.cs — 法术效果实体加载（行 98-113）
```csharp
this.LoadActor(GAME_TAG.TAG_SCRIPT_DATA_ENT_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_1,
    entity.IsControlledByFriendlySidePlayer());
this.LoadActor(GAME_TAG.TAG_SCRIPT_DATA_ENT_2, GAME_TAG.TAG_SCRIPT_DATA_NUM_2,
    !entity.IsControlledByFriendlySidePlayer());
```
NUM_1 与 ENT_1 配对传给 `LoadActor`，代表友方玩家 actor。

#### BaconTriggerProgressSpell.cs / BaconBaubleUpbeatSpell.cs — 战棋法术进度（行 29-91 / 25-28）
```csharp
// 写入和读取 NUM_1 用于战棋触发进度追踪
entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1)
entity.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, ...)
```

### 模式八：UI 面板展示

#### PlayerEnchantmentWidget.cs — 附魔数值展示（行 76-96）
```csharp
case PlayerEnchantmentType.SHOP_MINION_STATS_BUFF:
    this.UpdateFromPlayerEnchantmentXY("BG28_886e2",
        GAME_TAG.TAG_SCRIPT_DATA_NUM_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
    return;
case PlayerEnchantmentType.BLOOD_GEM_BUFF:
    this.UpdateFromPlayerEnchantmentXY("BG26_159pe",
        GAME_TAG.TAG_SCRIPT_DATA_NUM_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
    return;
```
`UpdateFromPlayerEnchantmentXY` 同时读取 NUM_1（攻击加成）和 NUM_2（生命加成），展示 "+X/+Y" 格式的附魔效果。

#### Banner.cs — 任务进度 banner（行 65-96）
```csharp
this.SetBannerRow(0, GameStrings.Get("GAMEPLAY_ATTACK_1"),
    entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) == 1);
```
NUM_1 作为布尔标记（==1），用于任务进度 UI 的完成行高亮。

### 模式九：佣兵系统

#### CollectionUtils.cs — 佣兵技能升级（行 409-417, 1022-1027）
```csharp
// 升级数值叠加（行 409）
CollectionUtils.UpdateCardTag(lettuceAbilityTierDataModel2.AbilityTierCard,
    GAME_TAG.TAG_SCRIPT_DATA_NUM_1,
    entityDef2.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1),
    abilityBaseMods.ScriptDataNum1Change, false, false, flag2);

// 变化检测（行 1022）
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging =
    (GetCardTagValue(baseCard, NUM_1) != GetCardTagValue(upgradeCard, NUM_1));
```
佣兵技能升级时既更新（`UpdateCardTag`）又检测（不等号比较）NUM_1 的变化。

#### LettuceMissionEntity.cs — 佣兵附魔归属判定（行 1347-1353）
```csharp
foreach (global::Entity entity in card.GetEntity().GetEnchantments())
{
    if (entity.GetCardId().Equals("LETL_000_07e")
        && entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) == pointOfViewMercenary.GetEntityId())
    {
        flag = true;
        break;
    }
}
```
NUM_1 在此处作为 entityId 使用——与佣兵的 entityId 比较，判断某个附魔是否属于当前视角的佣兵。这决定了弱点 Splat 提示是否显示。

### GAME_TAG.cs — 枚举定义（行 13）
```csharp
TAG_SCRIPT_DATA_NUM_1 = 2,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_2 | 3 | 同系列槽位 2——最常与 NUM_1 配对使用（ScriptDataNum1Num2、Galakrond、AltTextEntityPower、BGQuest、战棋画廊等） |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 同系列槽位 3——AlternateCardTextWithe/PlayerLeaderboard 中同批读取/写入 |
| TAG_SCRIPT_DATA_NUM_4 | 2919 | 同系列槽位 4 |
| TAG_SCRIPT_DATA_NUM_5 | 2920 | 同系列槽位 5 |
| TAG_SCRIPT_DATA_NUM_6 | 2921 | 同系列槽位 6 |
| TAG_SCRIPT_DATA_ENT_1 | 4 | 同系列实体引用槽位 1——DemonicProjectPlaySpell 中与 NUM_1 配对传给 LoadActor |
| TAG_SCRIPT_DATA_ENT_2 | 5 | 同系列实体引用槽位 2 |
| USE_ALTERNATE_CARD_TEXT | 955 | 多处在 OnTagChange/SetTag 中与 NUM_1 并列处理 |
| POWERED_UP | 386 | AlternateCardTextWithe builder 的 OnTagChange 中与 NUM_1 同批监听 |

## 值语义

**类型**：数值（用途由脚本/系统定义，无固定语义——同一个 tag ID 在不同上下文中可为计数器、entityId、枚举、布尔标记）

| 值类别 | 语义 | 代表性代码 |
|--------|------|-----------|
| 0 | 未设置 / 空（默认值） | 所有 builder 的非零判断，CARD_TAG 中 123 条记录为 0 |
| 1 | 单一触发/布尔真 | Banner.cs (==1 判定), TB 中的布尔语义 |
| 1-12（小值） | 计数器/等级/属性（法术石等级、祈愿次数、战棋属性） | ScriptDataNum1Num2、GameplayStringTextBuilder、SpellAbsorbCardTextBuilder |
| TAG_RACE 枚举值 | 战棋任务目标种族 / 调查目标种族 | BGQuestCardTextBuilder `(TAG_RACE)entity.GetTag(NUM_1)`、InvestigateCardTextBuilder |
| TAG_CLASS 枚举值 | 关联职业 | ReferenceScriptDataNum1Class `(TAG_CLASS)entity.GetTag(NUM_1)` |
| entityId（大数值/随机） | 关联引用实体（通过 GameState.GetEntity() 查找） | AltTextScriptDataNum1Num2EntityPower、ReferenceScriptDataNum1Entity*、HeraldCardTextBuilder |
| card DBID（大数值） | 关联卡牌（通过 GameDbf.Card.GetRecord() 查找） | ReferenceScriptDataNum1CardDBIDCardTextBuilder |
| 0/1（boolean） | 布尔标记 | Banner.cs `== 1`、TB_TrollsWeek1、QuestProgressUI |
| TB 特定值 | 酒馆乱斗 Boss ID、进度值 | TB_Henchmania、TB_EVILBRM、TB_Carousel |

CARD_TAG 中 5547 条记录，值分布：0=123, 1=748, 2=800, 3=651, 4=654, 5=534, 6=293, 7=131, 8=278, 9=129, 10=336, 11=60, 12=155, 13=64, 14=84, 15=112, 16=55, 17=18, 18=38, 19=7, 20=97, 21=9, 22=8, 23=8, 24=6, 25=35, 26=1, 27=1, 28=4, 29=4, 30=17, 35=3, 40=19, 45=1, 50=10, 60=6, 70=1, 75=1, 80=2, 90=1, 92=7, 99=1, 100=5, 120=1, 150=2, 1087=1, 1088=2, 1089=2, 4615=1, 78003=1, 108974=1, 108977=1, 109034=1, 109035=1, 109036=1, 109037=1, 109038=1, 109039=1, 109040=1, 109041=1, 109042=1, 109043=1, 109044=1, 109045=1, 121758=1, 122849=1, 122876=1, 122972=1, 123141=1, 123743=1。所有记录 isReferenceTag=0、isPowerKeywordTag=0。极端大值（78003+）推测为 card DBID 或 entityId 引用。
