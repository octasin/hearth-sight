# TAG_SCRIPT_DATA_NUM_2 (3)

## 机制

通用编号数据槽位 2——`TAG_SCRIPT_DATA_NUM_*` 系列（NUM_1 到 NUM_6，共 6 个）的第二个槽位。CardTextBuilder 子类读取此 tag 的值，按各自的公式解读并格式化到卡牌文本中。

与 NUM_1 不同，NUM_2 在客户端有多次 **写入** 操作（SetTag），主要发生在战棋系统从服务端接收数据后覆盖实体定义。消费端大部分是 GetTag 读取，集中在**卡牌文本展示**（CardTextBuilder 子类），另有少量 UI 系统（如 PlayerEnchantmentWidget、DemonicProjectPlaySpell）读取。

同一个 tag ID 在不同卡牌/系统中可以是计数器、枚举值、实体 ID、布尔标记、最大值上限等。具体含义由使用该 tag 的 CardTextBuilder 子类决定——每个 builder 按自己的公式解读 NUM_2 的值。

### 值的来源

- **主要来源**：dbf（CARD_TAG 表）静态初始值 + 游戏系统运行时通过 SetTag 写入。客户端可见的写入来自战棋 UI 系统。
- **客户端写入**（SetTag）：战棋系统（BattlegroundsMinionGalleryManager、PlayerLeaderboardPlayerOverlay）从服务端获取随从/饰品数据后，通过 SetTag 覆盖实体定义的 NUM_2 值以用于展示。
- **dbf 静态初始值**：CARD_TAG 表中有 2079 条记录，定义了卡牌的初始 NUM_2 值。此外还有 MYTHIC_ABILITY_SCALING_CARD_TAG（佣兵技能神话缩放）和 MYTHIC_EQUIPMENT_SCALING_DESTINATION_CARD_TAG（佣兵装备神话缩放目标）中的记录。

### 生命周期

- **初始值**：来自 dbf（CARD_TAG 表中的静态值；2079 条记录中值 0 仅 30 条，多数卡牌有非零初始值）。
- **对局中写入**：游戏系统通过 SetTag 写入新值（如战棋画廊、排行榜面板从服务端获取数据后覆写）。
- **客户端覆写**：战棋画廊/排行榜等 UI 系统从服务端获取数据后，通过 SetTag 覆写实体定义上的值。
- **展示时读取**：卡牌的 CardTextBuilder.BuildCardTextInHand/BuildCardTextInHistory 以及 OnTagChange 回调中读取。
- **对局结束后**：值随实体销毁而消失（从游戏生命周期推断，客户端中无直接的 tag 销毁代码）。

## 代码引用

### ScriptDataNum1Num2CardTextBuilder.cs — 通用双值格式化（行 13-24, 27-38, 41-51, 54-64, 67-82）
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
最通用的消费模式：将 NUM_1 和 NUM_2 的值作为两个参数格式化到卡牌模板文本中。OnTagChange 监听 NUM_1 和 NUM_2（`tag - NUM_1 <= 1` 覆盖 ID 2 和 3），变化时刷新卡牌文本。

### AltTextScriptDataNum1Num2EntityPowerCardTextBuilder.cs — NUM_2 作为实体引用（行 37-67）
```csharp
private string BuildTextWithReferenceEntityPowers(Entity entity)
{
    string text = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
    // ...
    Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
    Entity entity3 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2));
    // ...
    if (entity2 != null && entity3 != null)
    {
        text = this.GetAlternateCardText(text, 1);
        string text3 = entity2.GetCardTextBuilder().BuildCardTextInHand(entity2);
        string text4 = entity3.GetCardTextBuilder().BuildCardTextInHand(entity3);
        // 清理 markup、去掉末尾句号
        text2 = string.Format(text, text3, text4);
    }
    // ...
}
```
NUM_1 和 NUM_2 的值都被当作 entityId，通过 `GameState.Get().GetEntity()` 获取关联实体，然后构建关联实体的卡牌文本并嵌入当前卡牌描述。

### GalakrondCounterCardTextBuilder.cs — NUM_2 与 NUM_1 比较判定（行 13-19）
```csharp
public override string BuildCardTextInHand(Entity entity)
{
    string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
    string newValue = (entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2) - entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) == 1)
        ? GameStrings.Get("GALAKROND_ONCE")
        : GameStrings.Get("GALAKROND_TWICE");
    string text = rawCardTextInHand.Replace("@", newValue);
    return TextUtils.TransformCardText(entity, text);
}
```
伽拉克隆祈愿计数：`NUM_2 - NUM_1 == 1` 表示祈愿了一次（显示 "once"），否则表示祈愿了两次（显示 "twice"）。差值为 1 的判定说明 NUM_1 和 NUM_2 在这里是成对的计数器（当前 vs 目标）。

### GameplayStringTextBuilder.cs — NUM_1 进度 + NUM_2 上限（行 13-30, 65-90）
```csharp
public override string BuildCardTextInHand(Entity entity)
{
    string text = base.BuildCardTextInHand(entity);
    int num = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) + 1;
    int tag = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
    if (num > tag) { num = tag; }
    int num2 = text.IndexOf("@");
    if (num2 != -1)
    {
        string newValue = GameStrings.Get(this.GetGameStringsKey(entity.GetCardId()) + num.ToString());
        text = text.Substring(0, num2 + 1);
        text = text.Replace("@", newValue);
    }
    return text;
}
```
用于法术石等升级类卡牌（具体卡牌由 GameStrings 键和 dbf 确定）。NUM_1 是 0-based 的当前进度（+1 转为 1-based），NUM_2 是最大等级上限。如果当前进度超过上限则 clamp 到上限。根据进度值查找 GameStrings 键（如 `GAMEPLAY_DIAMOND_SPELLSTONE_1`）替换 @ 占位符。

### BGQuestCardTextBuilder.cs — NUM_2 作为 TAG_RACE 枚举（行 35-58）
```csharp
private static string BuildText(Entity entity)
{
    // ...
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
    // ...
}
```
战棋任务卡牌中，NUM_1 和 NUM_2 的值被强转为 `TAG_RACE` 枚举，用于展示任务所需种族名称（单数/复数通过 QUEST_PROGRESS_TOTAL 判断）。

### BattlegroundsMinionGalleryManager.cs — 服务端数据覆写（行 965-986, 1020-1031, 1059-1069）
```csharp
// 写入端：创建卡牌数据模型时
if (this.GetServerMinionDataIfDifferent(cardDBID, out value, out value2, out value3))
{
    cardDataModel.GameTagOverrides.Add(new GameTagValueDataModel
        { GameTag = GAME_TAG.TAG_SCRIPT_DATA_NUM_2, Value = value2 });
    // ...
}

// 读取端：比对是否需要更新服务器数据
if (entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) != cardData.Sdn1
    || entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2) != cardData.Sdn2)
{
    this.m_serverMinionData[cardData.CardDBID] =
        new ServerMinionData(cardData.Sdn1, cardData.Sdn2, entityDef.GetTag(GAME_TAG.TECH_LEVEL));
}
```
战棋随从画廊从服务端获取随从的实际 NUM_1/NUM_2/TECH_LEVEL 值，与实体定义比对后建立覆写缓存。此缓存随后被 BattlegroundsGuidePuck 等 UI 组件通过 SetTag 写入实体定义用于展示。

### PlayerLeaderboardPlayerOverlay.cs — 战棋排行榜写入（行 962-982, 1120-1144）
```csharp
// 初始化饰品 actor 时
EntityDef entityDef = fullDef.EntityDef.Clone();
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, trinketSDN1);
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, trinketSDN2);
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, trinketSDN3);
entityDef.SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, trinketAltText);

// 排行榜刷新时
this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2,
    this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2));
```
战棋排行榜面板用 SetTag 将服务端传来的数值写入实体定义。任务奖励和三种饰品（trinket）各有一组专用服务端 tag（如 `BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2`），客户端读取后通过 SetTag 中转写入 NUM_1/NUM_2/NUM_3。

### PlayerEnchantmentWidget.cs — 战棋玩家附魔 UI（行 58-101）
```csharp
case PlayerEnchantmentType.SHOP_MINION_STATS_BUFF:
    this.UpdateFromPlayerEnchantmentXY("BG28_886e2",
        GAME_TAG.TAG_SCRIPT_DATA_NUM_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
    return;
case PlayerEnchantmentType.NUM_FREE_REFRESHES:
    this.UpdateFromPlayerEnchantment("BGS_116e", GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
    return;
case PlayerEnchantmentType.BLOOD_GEM_BUFF:
    this.UpdateFromPlayerEnchantmentXY("BG26_159pe",
        GAME_TAG.TAG_SCRIPT_DATA_NUM_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
    return;
case PlayerEnchantmentType.BEETLES_BUFF:
    this.UpdateFromPlayerEnchantmentXY("BG31_808pe",
        GAME_TAG.TAG_SCRIPT_DATA_NUM_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
    return;
```
战棋玩家附魔 Widget 在多种附魔类型中读取 NUM_2（有时配合 NUM_1），从指定附魔实体上取值用于 UI 展示。SHOP_MINION_STATS_BUFF / BLOOD_GEM_BUFF / BEETLES_BUFF 用 `UpdateFromPlayerEnchantmentXY` 同时读 NUM_1 和 NUM_2（显示 "+X/+Y" 格式），NUM_FREE_REFRESHES 仅读 NUM_2。

### DemonicProjectPlaySpell.cs — 法术效果加载实体（行 98-113）
```csharp
private IEnumerator LoadAssets()
{
    Entity entity = base.GetSourceCard().GetEntity();
    this.LoadActor(GAME_TAG.TAG_SCRIPT_DATA_ENT_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_1,
        entity.IsControlledByFriendlySidePlayer());
    this.LoadActor(GAME_TAG.TAG_SCRIPT_DATA_ENT_2, GAME_TAG.TAG_SCRIPT_DATA_NUM_2,
        !entity.IsControlledByFriendlySidePlayer());
    // ...
}
```
恶魔计划法术效果中，NUM_2 与 SCRIPT_DATA_ENT_2 配对传给 `LoadActor`，对应对方玩家的 actor 加载。控制方判断由第三个参数 `!entity.IsControlledByFriendlySidePlayer()` 完成。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 同系列槽位 1——最常与 NUM_2 配对使用（伽拉克隆计数、实体引用、战棋画廊） |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 同系列槽位 3——战棋酒馆法术等需 4 值格式化的场景与 NUM_2 同时读取 |
| TAG_SCRIPT_DATA_NUM_4 | 2919 | 同系列槽位 4 |
| TAG_SCRIPT_DATA_NUM_5 | 2920 | 同系列槽位 5 |
| TAG_SCRIPT_DATA_NUM_6 | 2921 | 同系列槽位 6 |
| TAG_SCRIPT_DATA_ENT_1 | 4 | 同系列实体引用槽位 1——Reference 类 builder 用 ENT_1 作实体引用、NUM_2 作数值 |
| TAG_SCRIPT_DATA_ENT_2 | 5 | 同系列实体引用槽位 2——DemonicProjectPlaySpell 中与 NUM_2 配对 |
| TAG_RACE | 200 | BGQuestCardTextBuilder 和 ReferenceScriptDataNumCardRaceCardTextBuilder 中将 NUM_2 强转为 TAG_RACE |
| USE_ALTERNATE_CARD_TEXT | 255 | 多处在 OnTagChange/SetTag 中与 NUM_2 并列处理 |

## 值语义

**类型**：数值（用途由脚本/系统定义，无固定语义）

| 值类别 | 语义 | 代表性代码 |
|--------|------|-----------|
| 0 | 未设置 / 空（默认值） | 所有 builder 的非零判断 |
| 1-100 | 计数器/属性值（战棋属性、法术石等级、伽拉克隆计数） | ScriptDataNum1Num2CardTextBuilder、GameplayStringTextBuilder |
| TAG_RACE 枚举值 | 战棋任务目标种族 | BGQuestCardTextBuilder `(TAG_RACE)entity.GetTag(NUM_2)` |
| entityId（大数值） | 关联引用实体 | AltTextScriptDataNum1Num2EntityPowerCardTextBuilder `GameState.Get().GetEntity(NUM_2)` |
| 1-4（TB） | 酒馆乱斗选定 Boss ID（`TB_Henchmania.cs:91` `GetTag(NUM_2)` 与 Boss ID 比较） | TB_Henchmania, TB_EVILBRM |
| 0/1（boolean） | 布尔标记（`QuestProgressUI.cs:657` 用 `GetTag(NUM_2) != 0` 判断是否显示；`TB_TrollsWeek1.cs:77` 直接当 bool 用） | QuestProgressUI, TB_TrollsWeek1 |

CARD_TAG 中 2079 条记录，值分布：0=30, 1=285, 2=390, 3=293, 4=220, 5=136, 6=114, 7=29, 8=91, 9=34, 10=107, 12=60, 15=49, 20=41……极端值如 89781、9239875、121758 等（疑似 card DBID / entityId）。所有记录 isReferenceTag=0、isPowerKeywordTag=0。

