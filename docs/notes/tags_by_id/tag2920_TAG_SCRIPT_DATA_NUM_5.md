# TAG_SCRIPT_DATA_NUM_5 (2920)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 5 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 21 records (CARD_TAG 20 + MYTHIC_ABILITY_SCALING_CARD_TAG 1) | `_query_card_tag.py` → 20 cards

## 机制

通用编号数据槽位 5——`TAG_SCRIPT_DATA_NUM_*` 系列（NUM_1 到 NUM_6，共 6 个）的第五个槽位。CardTextBuilder 子类读取此 tag 的值，按各自的公式解读并格式化到卡牌文本中。

客户端消费全部为 **GetTag 读取**（无 SetTag 写入），集中在两个 CardTextBuilder（`AlternateCardTextWitheScriptDataCardTextBuilder` 和 `MultiAltTextScriptDataNumsCardTextBuilder`），作为模板占位符 `$5` 的参数替换到卡牌文本。此外在 CollectionUtils（佣兵升级变化检测）和 QuestProgressUI（部分 TB 卡牌的子种族判断）中有少量读取。

与 NUM_1/NUM_2 不同，NUM_5 的客户端消费非常纯粹——没有写入，没有 UI 面板直接读写，主要消费在展示层的文本格式化（两个 CardTextBuilder），外加佣兵升级变化检测和 QuestProgressUI 辅助判断。

### 值的来源

- **主要来源**：dbf（CARD_TAG 表）静态初始值。20 条记录（另加 1 条 MYTHIC_ABILITY_SCALING_CARD_TAG 记录用于佣兵技能神话缩放）。
- **客户端写入**：未在客户端代码中找到 SetTag 调用——所有代码引用均为 GetTag 读取。
- **服务端来源**（推测）：写入方未在客户端代码中发现，从系列使用模式推测来自服务端（power 脚本或战棋回合数据为特定卡牌设置 NUM_5 值）。

### 生命周期

- **初始值**：来自 dbf CARD_TAG 表（20 条，值 0=1, 1=3, 2=3, 3=2, 4=3, 5=5, 8=2, 9=1）。所有记录的 isReferenceTag=0、isPowerKeywordTag=0。
- **对局中写入**：未在客户端代码中发现写入。
- **展示时读取**：`AlternateCardTextWitheScriptDataCardTextBuilder` 和 `MultiAltTextScriptDataNumsCardTextBuilder` 的 `SubstituteScriptDataNums()` 中读取，作为模板参数 `$5`。
- **升级对比**：CollectionUtils 在佣兵技能升级时，比较基础卡与升级卡的 NUM_5 值是否变化来判断描述是否改变。

## 代码引用

### AlternateCardTextWitheScriptDataCardTextBuilder.cs — `SubstituteScriptDataNums()`（行 45-65）
```csharp
private string SubstituteScriptDataNums(string rawText, Entity entity)
{
    if (string.IsNullOrEmpty(rawText)) { return string.Empty; }
    if (entity == null) { return rawText; }
    return TextUtils.TryFormat(rawText, new object[]
    {
        "",
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_1),
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_2),
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_3),
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_4),
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_5),
        this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_6)
    });
}
```
将 NUM_1~NUM_6 的值分别替换到卡牌模板文本的 `$1`~`$6` 占位符中。NUM_5 对应 `$5`。注意 `$0` 始终为空字符串。

### MultiAltTextScriptDataNumsCardTextBuilder.cs — `SubstituteScriptDataNums()`（行 101-120，Entity 版本；行 123-142，EntityDef 版本）
```csharp
// Entity 版本 (行 111-118)
return TextUtils.TryFormat(rawText, new object[]
{
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_1),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_2),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_3),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_4),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_5),
    this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_6)
});
```
两种重载（Entity / EntityDef）均读取全部 6 个 NUM tag。NUM_5 通过 `GetTagText()` 读取——若该 tag 被配置为 `CardDBID` 引用类型（通过 `SetTagRefType()`），则解析为对应卡牌的本地化名称，否则直接返回数值字符串。

### CollectionUtils.cs — 佣兵升级变化检测（行 1022-1027）
```csharp
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging = (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_1) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging |= (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_2) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_2));
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging |= (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_3) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_3));
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging |= (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_4) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_4));
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging |= (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_5) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_5));
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging |= (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_6) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_6));
```
佣兵技能升级时检测 NUM_1~NUM_6 任一变化则认为描述改变。这是展示层判断——不影响游戏逻辑。

### QuestProgressUI.cs — 子种族判断辅助（行 654-664, 663-680）
```csharp
GAME_TAG[] array = new GAME_TAG[]
{
    GAME_TAG.TAG_SCRIPT_DATA_NUM_1,
    GAME_TAG.TAG_SCRIPT_DATA_NUM_2,
    GAME_TAG.TAG_SCRIPT_DATA_NUM_3,
    GAME_TAG.TAG_SCRIPT_DATA_NUM_4,
    GAME_TAG.TAG_SCRIPT_DATA_NUM_5,
    GAME_TAG.TAG_SCRIPT_DATA_NUM_6
};
int num = 0;
foreach (GAME_TAG enumTag in array)
{
    int tag = entity.GetTag(enumTag);
    Entity entity2 = GameState.Get().GetEntity(tag);
    if (entity2 == null) { break; }
    List<TAG_RACE> races = entity2.GetRaces();
    // ...
}
```
迭代 NUM_1~NUM_6 值作为实体 ID 查找关联实体，收集其种族信息用于任务进度 UI 的 banner 展示。遇到空实体即 `break` 停止遍历——因此这 6 个槽位形成有序链。

### GAME_TAG.cs — 枚举定义（行 21）
```csharp
TAG_SCRIPT_DATA_NUM_5,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 同系列槽位 1——同一 builder 的 `$1` 占位符 |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 同系列槽位 2——同一 builder 的 `$2` 占位符 |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 同系列槽位 3——同一 builder 的 `$3` 占位符 |
| TAG_SCRIPT_DATA_NUM_4 | 2919 | 同系列槽位 4——同一 builder 的 `$4` 占位符 |
| TAG_SCRIPT_DATA_NUM_6 | 2921 | 同系列槽位 6——同一 builder 的 `$6` 占位符，QuestProgressUI 中同链 |
| USE_ALTERNATE_CARD_TEXT | 955 | AlternateCardTextWitheScriptData 的 OnTagChange 中与 NUM_5 并列监听 |

## 值语义

**类型**：数值（用途由脚本/系统定义，无固定语义）

| 值范围 | 语义 | 代码依据 |
|--------|------|----------|
| 0 | 未设置/默认值 | CARD_TAG 中 1 条记录为 0 |
| 1-9 | 模板参数值 | 所有 GetTag 读点作为 `$5` 替换到卡牌文本 |
| 任意整数 | 框架层面支持 `SetTagRefType(CardDBID)` 配置（与 NUM_6 同机制），可将值解析为卡牌名称。但现有代码中未发现 NUM_5 的实际 CardDBID 注册（已知注册仅有 NUM_6） | `GetTagText()` 通用逻辑支持 CardDBID 模式 |

CARD_TAG 中 20 条记录的值分布：0=1, 1=3, 2=3, 3=2, 4=3, 5=5, 8=2, 9=1。另有 1 条 MYTHIC_ABILITY_SCALING_CARD_TAG 记录（m_tagScaleValue=1）。所有记录 isReferenceTag=0、isPowerKeywordTag=0。
