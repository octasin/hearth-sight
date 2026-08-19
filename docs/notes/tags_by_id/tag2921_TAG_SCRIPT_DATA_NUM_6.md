> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 8 files, 15 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 21 records (CARD_TAG 21) | `_query_card_tag.py` → 21 cards

# TAG_SCRIPT_DATA_NUM_6 (2921)

## 机制

通用编号数据槽位 6——`TAG_SCRIPT_DATA_NUM_*` 系列（NUM_1 到 NUM_6，共 6 个）的第六个（最后一个）槽位。CardTextBuilder 子类读取此 tag 的值，按各自的公式解读并格式化到卡牌文本中。

在 NUM 系列中，NUM_6 有**独特的用途**——它是唯一被用作 **战棋饰品（trinket）槽位类型标识** 的 tag：

- **战棋饰品定位**：`BigCard.cs`、`TeammateHeroViewer.cs`、`ZoneBattlegroundTrinket.cs` 中，NUM_6 值（1/2/3/4）决定饰品的布局位置和缩放。值为 3 表示"类英雄技能饰品"（trinket hero power），值为 4 表示"任务奖励饰品"（trinket quest reward），值 1/2 对应常规饰品位置。
- **CardDBID 引用**：`CardTextBuilderFactory.cs` 创建 `MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS_REF_SDN6_CARD_DBID` 类型 builder 时，调用 `SetTagRefType(NUM_6, CardDBID)`——NUM_6 的值被解释为卡牌数据库 ID，`GetTagText()` 将其解析为对应卡牌的本地化名称。
- **模板占位符**：`AlternateCardTextWitheScriptDataCardTextBuilder` 和 `MultiAltTextScriptDataNumsCardTextBuilder` 中作为 `$6` 参数。

### 值的来源

- **主要来源**：dbf（CARD_TAG 表）静态初始值。21 条记录。
- **客户端写入**：在已阅读的代码中**未发现**对实体调用 `SetTag(NUM_6, value)` 的写入代码。所有代码引用（BigCard.cs、TeammateHeroViewer.cs、ZoneBattlegroundTrinket.cs、CardTextBuilderFactory.cs 等）均为 GetTag 读取。index 的 ref_types 中含有 SetTag，这是因 `CardTextBuilderFactory.cs:79` 的 `SetTagRefType(NUM_6, CardDBID)` 方法名包含 "SetTag" 字符串被索引匹配——`SetTagRefType` 是 builder 配置方法（设置 tag 值的解析方式，如 CardDBID），而非向实体写入 tag 值。

### 生命周期

- **初始值**：来自 dbf CARD_TAG 表（21 条）。所有记录的 isReferenceTag=0、isPowerKeywordTag=0。
- **对局中写入**：未在客户端代码中发现 `SetTag(NUM_6, value)` 调用的写入。dbf 中的大值（113796+）与战棋饰品 card DBID 范围对齐，这些值来自服务端数据——具体是服务端在创建实体时设置还是客户端接收消息时设置，从当前客户端代码中无法确认。
- **展示时读取**：多个 CardTextBuilder 的格式化流程中、BigCard 缩放计算中、TeammateHeroViewer 布局中、ZoneBattlegroundTrinket 区域判定中。

## 代码引用

### BigCard.cs — 战棋饰品大卡缩放判定（行 654-676, 718-728, 949-958）
```csharp
// 正面朝己方（行 654-656）
if (entity.IsBattlegroundTrinket() && entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6) == 3)
{
    result = platformScale.m_BigCardScale_BaconTrinketHeropower;
}
else if (entity.IsBattlegroundTrinket() && entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6) == 4)
{
    result = platformScale.m_BigCardScale_BaconTrinketQuestReward;
}

// 正面朝对手（行 718-729）
if (entity2.IsBattlegroundTrinket())
{
    if (entity2.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6) == 3)
        result = platformScale.m_BigCardScale_BaconTrinketHeropower;
    else if (entity2.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6) == 4)
        result = platformScale.m_BigCardScale_BaconTrinketQuestReward;
    else
        result = platformScale.m_BigCardScale_BaconTrinket;
}

// Tooltip 骨源位置（行 949）
if (entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6) == 3) { /* 左侧 */ } else { /* 右侧 */ }
```
NUM_6 在 BigCard 中有 5 处读取点，全部用于判断战棋饰品的子类型（trinket 大类下的 4 个子类），从而选择不同的大卡缩放比例和 tooltip 朝向。值 3/4 分别对应类技能饰品和任务奖励饰品，其他值（默认/1/2）用基础缩放。

### TeammateHeroViewer.cs — 队友英雄区域饰品布局（行 113, 158-177）
```csharp
// 行 113: 类技能饰品判定
bool flag2 = actor.GetEntity().GetCardType() == TAG_CARDTYPE.BATTLEGROUND_TRINKET 
    && actor.GetEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6) == 3;

// 行 156-177: BATTLEGROUND_TRINKET 分支
switch (actor.GetEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6))
{
    case 1:
        actor.GetCard().transform.position = this.m_trinket1Pos;
        actor.GetCard().transform.localScale = this.m_trinket1Scale;
        break;
    case 2:
        actor.GetCard().transform.position = this.m_trinket2Pos;
        actor.GetCard().transform.localScale = this.m_trinket2Scale;
        break;
    case 3:
        break; // 类技能饰品不在此 branch 设置位置（由 HERO_POWER 分支处理）
    case 4:
        actor.GetCard().transform.position = this.m_trinketQuestRewardPos;
        actor.GetCard().transform.localScale = this.m_trinketQuestRewardScale;
        break;
    default:
        Log.All.PrintWarning(string.Format("Unknown trinket zone slot: {0}", 
            actor.GetEntity().GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6)), ...);
        break;
}
```
NUM_6 作为饰品槽位编号：1=饰品槽1, 2=饰品槽2, 3=类技能饰品（由英雄技能区域处理），4=任务奖励饰品。default 分支打印警告日志。

### ZoneBattlegroundTrinket.cs — 饰品区域接受判定（行 26-28）
```csharp
int tag = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6);
bool flag = tag == 3 && entity.GetTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX) >= 1;
return (this.slot == 4 && flag) || ((this.slot != 3 || !flag) && tag == this.slot);
```
饰品进入区域时，根据 NUM_6 值判断该饰品应放入哪个槽位（slot）。slot 4 接受值为 3 且有 ADDITIONAL_HERO_POWER_INDEX 的饰品；其他 slot 直接匹配 NUM_6 == slot。

### CardTextBuilderFactory.cs — CardDBID 引用类型注册（行 76-81）
```csharp
case Assets.Card.CardTextBuilderType.MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS_REF_SDN6_CARD_DBID:
{
    MultiAltTextScriptDataNumsCardTextBuilder multiAltTextScriptDataNumsCardTextBuilder = ...;
    multiAltTextScriptDataNumsCardTextBuilder.SetTagRefType(
        GAME_TAG.TAG_SCRIPT_DATA_NUM_6, 
        MultiAltTextScriptDataNumsCardTextBuilder.TagReferenceType.CardDBID);
    return multiAltTextScriptDataNumsCardTextBuilder;
}
```
当卡牌的 CardTextBuilderType 为 `MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS_REF_SDN6_CARD_DBID` 时，创建 MultiAltText builder 并将 NUM_6 标记为 CardDBID 引用类型。之后 `GetTagText(NUM_6)` 会将 NUM_6 的值当作 card DBID，通过 `GameDbf.Card.GetRecord()` 查询并返回卡牌本地化名称。

### MultiAltTextScriptDataNumsCardTextBuilder.cs — `GetTagText_CardDBID()`（行 160-173）
```csharp
private string GetTagText_CardDBID(EntityBase entityBase, GAME_TAG tag)
{
    int tag2 = entityBase.GetTag(tag);
    string result = GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
    if (tag2 != 0)
    {
        CardDbfRecord record = GameDbf.Card.GetRecord(tag2);
        if (record != null) { result = record.Name; }
    }
    return result;
}
```
当 tag 被配置为 CardDBID 引用类型时调用此方法——将 tag 值解析为 card DBID，查找并返回卡牌名称。

### AlternateCardTextWitheScriptDataCardTextBuilder.cs — `SubstituteScriptDataNums()`（行 60-63）
```csharp
this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_6)  // 模板 $6
```

### CollectionUtils.cs — 佣兵升级变化检测（行 1027）
```csharp
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging |= 
    (GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_6) != GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_6));
```

### QuestProgressUI.cs — 子种族查找链（行 661）
```csharp
GAME_TAG.TAG_SCRIPT_DATA_NUM_6  // 链中最后一跳
```

### GAME_TAG.cs — 枚举定义（行 23）
```csharp
TAG_SCRIPT_DATA_NUM_6,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 同系列槽位 1——同一 builder 的 `$1` |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 同系列槽位 2——同一 builder 的 `$2` |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 同系列槽位 3——同一 builder 的 `$3` |
| TAG_SCRIPT_DATA_NUM_4 | 2919 | 同系列槽位 4——同一 builder 的 `$4` |
| TAG_SCRIPT_DATA_NUM_5 | 2920 | 同系列槽位 5——同一 builder 的 `$5` |
| ADDITIONAL_HERO_POWER_INDEX | 3919 | ZoneBattlegroundTrinket 和 TeammateHeroViewer 中与 NUM_6==3 联合判断 |
| USE_ALTERNATE_CARD_TEXT | 955 | MultiAltText builder 和 AlternateCardTextWithe builder 的 OnTagChange 中并列监听 |

## 值语义

**类型**：数值 + 引用（可通过 CardTextBuilderFactory 配置为 CardDBID 引用类型）

| 值 | 语义 | 代码依据 |
|-----|------|----------|
| 1 | 战棋饰品槽位 1（常规饰品 1） | TeammateHeroViewer.cs switch case 1, ZoneBattlegroundTrinket.cs tag==slot |
| 2 | 战棋饰品槽位 2（常规饰品 2） | TeammateHeroViewer.cs case 2 |
| 3 | 类英雄技能饰品（trinket hero power） | BigCard.cs, TeammateHeroViewer.cs case 3, ZoneBattlegroundTrinket.cs flag 判断 |
| 4 | 任务奖励饰品（trinket quest reward） | BigCard.cs, TeammateHeroViewer.cs case 4 |
| 113796-113886 | Card DBID 引用（巨型/相关卡牌 ID） | CARD_TAG 中的大值，与战棋 TRINKET card DBID 范围重叠。MultiAltText CardDBID 模式解析为卡牌名称 |
| 其他整数 | 模板参数值（`$6`） | AlternateCardText/CollectionUtils/QuestProgressUI 中作普通数值 |

CARD_TAG 中 21 条记录，值：1=4, 2=2, 3=2, 4=2, 113796=1, 113797=1, 113798=1, 113799=1, 113801=1, 113802=1, 113882=1, 113884=1, 113886=1, 120225=1, 123456=1。所有记录 isReferenceTag=0、isPowerKeywordTag=0。大值（113796+）全部为战棋饰品/奖励卡的 card DBID，与 MultiAltText CardDBID 引用模式一致。
