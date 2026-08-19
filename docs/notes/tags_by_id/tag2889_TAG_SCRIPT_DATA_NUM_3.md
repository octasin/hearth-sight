# TAG_SCRIPT_DATA_NUM_3 (2889)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 6 files, 16 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 245 records (CARD_TAG 203 + MODIFIED_LETTUCE_ABILITY_CARD_TAG + MYTHIC_ABILITY_SCALING_CARD_TAG + MYTHIC_EQUIPMENT_SCALING_CARD_TAG + MYTHIC_EQUIPMENT_SCALING_DESTINATION_CARD_TAG + SUBSET_RULE 42) | `_query_card_tag.py` → 203 cards

## 机制

通用编号数据槽位 3——`TAG_SCRIPT_DATA_NUM_*` 系列（NUM_1 到 NUM_6，共 6 个）的第三个槽位。CardTextBuilder 子类读取此 tag 的值，按各自的公式解读并格式化到卡牌文本中。

消费方式有 GetTag 读取和 **少量 SetTag 写入**。主要使用者：
- `AlternateCardTextWitheScriptDataCardTextBuilder` 和 `MultiAltTextScriptDataNumsCardTextBuilder`：作为模板占位符 `$3` 的参数替换
- `BattlegroundsTavernSpellCardTextBuilder`：战棋酒馆法术展示，运行时攻击 buff 动态叠加
- `PlayerLeaderboardPlayerOverlay`：战棋排行榜饰品（trinket）系统的 **写入端**——将服务端 trinket SDN 数据通过 SetTag 写入实体定义，用于展示
- `CollectionUtils`：佣兵技能升级变化检测
- `QuestProgressUI`：部分 TB 卡牌的子种族查找链

NUM_3 相比 NUM_4/NUM_5 消费更丰富——既有展示层的格式化读取，又有战棋排行榜的 SetTag 写入。

### 值的来源

- **主要来源**：dbf（CARD_TAG 表）静态初始值。203 条记录。
- **客户端写入**（SetTag）：`PlayerLeaderboardPlayerOverlay.InitTrinketActor()` 和 `UpdateTrinketTags()` 中，将服务端传来的 BACON_HERO_*_TRINKET_LEADERBOARD_SDN3 值通过 SetTag 写入饰品实体的 **EntityDef 克隆体**的 NUM_3（不修改 dbf 静态数据）。
- **运行时叠加**：`BattlegroundsTavernSpellCardTextBuilder.BuildCardTextInHand(EntityDef)` 展示时，NUM_3 的 dbf 值会叠加 `TAVERN_SPELL_ATTACK_INCREASE` 和 `BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK`（展示层临时计算，不写回）。

### 生命周期

- **初始值**：来自 dbf CARD_TAG 表（203 条，值 0~123692）。所有记录的 isReferenceTag=0、isPowerKeywordTag=0。
- **对局中写入**（战棋）：排行榜面板初始化/刷新饰品时，SetTag 写入服务端传来的数据。
- **展示时读取**：多个 CardTextBuilder.BuildCardTextInHand 和 SubstituteScriptDataNums 中读取。
- **动态叠加**：酒馆法术展示时 dbf 值 + 运行时标签 = 最终展示值（纯展示计算）。
- **升级对比**：CollectionUtils 中判断佣兵技能升级前后是否变化。

## 代码引用

### AlternateCardTextWitheScriptDataCardTextBuilder.cs — `SubstituteScriptDataNums()`（行 45-65）
```csharp
return TextUtils.TryFormat(rawText, new object[]
{
    "",
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_1),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_2),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_3),  // ← 第4个参数($3)
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_4),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_5),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_6)
});
```
NUM_1~NUM_6 对应 `$1`~`$6`。`$0` 为空字符串。`GetTagText()` 直接返回 `GetTag(tag).ToString()`。

### BattlegroundsTavernSpellCardTextBuilder.cs — `BuildCardTextInHand(Entity)`（行 49-51）与 `BuildCardTextInHand(EntityDef)`（行 93-99, 109-114）
```csharp
// Entity 版本（直接读取）：
string text4 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3).ToString();

// EntityDef 版本（动态叠加）：
int num3 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3);
if (entity != null)
{
    num3 += entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE);
}
if (this.m_source != null)
{
    num3 += this.m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK);
}
// num3 作为第 3 个参数传给 TextUtils.TryFormat()
```
战棋酒馆法术的 NUM_3 代表攻击属性。展示时叠加玩家侧的攻击 buff。NUM_3/NUM_4 在此 builder 中成对：攻击（NUM_3）/ 生命（NUM_4）。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()` 写入（行 1121-1127, 1134, 1141）
```csharp
public void UpdateTrinketTags()
{
    if (this.m_trinketActor1 != null)
    {
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, ...SDN1);
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, ...SDN2);
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, ...SDN3);
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, ...);
    }
    if (this.m_trinketActor2 != null) { /* 同样写入 NUM_1/NUM_2/NUM_3 */ }
    if (this.m_trinketActorHeroPower != null) { /* 同样写入 NUM_1/NUM_2/NUM_3 */ }
}
```
排行榜刷新时，将三种饰品各自的 BACON_HERO_*_TRINKET_LEADERBOARD_SDN3 值写入对应饰品 actor 的 NUM_3，驱动文本展示更新。

### PlayerLeaderboardPlayerOverlay.cs — `InitTrinketActor()` 初始化写入（行 1147-1193）
```csharp
EntityDef entityDef = fullDef.EntityDef.Clone();
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, trinketSDN1);
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, trinketSDN2);
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, trinketSDN3);
entityDef.SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, trinketAltText);
```
创建饰品 actor 时立即写入 NUM_1~NUM_3 + USE_ALTERNATE_CARD_TEXT。注意此方法只写 NUM_1~NUM_3，不写 NUM_4~NUM_6——推测战棋排行榜饰品卡牌模板只用到了 `$1`~`$3` 占位符（需查看饰品卡牌模板文本确认，属信息边界）。

### MultiAltTextScriptDataNumsCardTextBuilder.cs — `SubstituteScriptDataNums()`（行 111-118, 133-140）
```csharp
this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_3)  // Entity 版本
this.GetTagText(entityDef, GAME_TAG.TAG_SCRIPT_DATA_NUM_3) // EntityDef 版本
```
两个重载均读取 NUM_3。`GetTagText()` 支持 CardDBID 引用类型配置。

### CollectionUtils.cs — 佣兵技能升级变化检测（行 1024）
```csharp
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging |= (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_3) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_3));
```
比较佣兵技能升级前后的 NUM_3 值。

### QuestProgressUI.cs — 子种族查找链（行 654-670）
```csharp
GAME_TAG[] array = new GAME_TAG[]
{
    GAME_TAG.TAG_SCRIPT_DATA_NUM_1, GAME_TAG.TAG_SCRIPT_DATA_NUM_2,
    GAME_TAG.TAG_SCRIPT_DATA_NUM_3, GAME_TAG.TAG_SCRIPT_DATA_NUM_4,
    GAME_TAG.TAG_SCRIPT_DATA_NUM_5, GAME_TAG.TAG_SCRIPT_DATA_NUM_6
};
foreach (GAME_TAG enumTag in array)
{
    int tag = entity.GetTag(enumTag);
    Entity entity2 = GameState.Get().GetEntity(tag);
    if (entity2 == null) { break; }
    // 收集 entity2 的种族...
}
```
NUM_3 是 6 个槽位链中的第 3 跳，值作为 entityId 查找关联实体。

### GAME_TAG.cs — 枚举定义（行 17）
```csharp
TAG_SCRIPT_DATA_NUM_3 = 2889,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 同系列槽位 1——战棋排行榜中一起 SetTag，所有 builder 中一起读取 |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 同系列槽位 2——同上，BattlegroundsTavernSpell 中一一对应 |
| TAG_SCRIPT_DATA_NUM_4 | 2919 | 同系列槽位 4——BattlegroundsTavernSpell 中 NUM_3(攻击)/NUM_4(生命) 成对 |
| TAG_SCRIPT_DATA_NUM_5 | 2920 | 同系列槽位 5 |
| TAG_SCRIPT_DATA_NUM_6 | 2921 | 同系列槽位 6——MultiAltText/QuestProgressUI 中同一数组 |
| USE_ALTERNATE_CARD_TEXT | 955 | 战棋排行榜饰品中与 NUM_3 同时 SetTag |
| TAVERN_SPELL_ATTACK_INCREASE | 3989 | 战棋酒馆法术中运行时叠加到 NUM_3 展示值 |
| BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK | 4711 | 进化机制中叠加到 NUM_3 展示值 |
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 | 4218 | 服务端第一饰品数据→客户端 NUM_3 |
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3 | 4219 | 服务端第二饰品数据→客户端 NUM_3 |
| BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3 | 4220 | 服务端技能饰品数据→客户端 NUM_3 |

## 值语义

**类型**：数值（用途由脚本/系统定义，无固定语义）

| 值范围 | 语义 | 代码依据 |
|--------|------|----------|
| 0 | 未设置/默认值 | CARD_TAG 中 25 条记录为 0 |
| 1-80 | 模板参数值 / 酒馆法术攻击属性 | BattlegroundsTavernSpell 中代表攻击值，其他 builder 中作模板参数 |
| 105953-123692 | 可能的 card DBID 引用 | CARD_TAG 中出现的大值，与 TAG_SCRIPT_DATA_NUM_2 的大值范围类似（推测为实体引用） |

CARD_TAG 中 203 条记录，值分布集中在 0-20（0=25, 1=19, 2=23, 3=12, 4=15, 5=9, 6=7, 7=3, 8=10, 9=2, 10=26, 12=6, 14=4, 15=6, 17=4, 18=4, 19=4, 20=7, 25=2, 30=2, 40=1, 60=1, 70=1, 80=2），另有极端值如 105953、105954、121757、122874、122971、123139、123692。所有记录 isReferenceTag=0、isPowerKeywordTag=0。
