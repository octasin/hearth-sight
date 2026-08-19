# TAG_SCRIPT_DATA_NUM_4 (2919)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 5 files, 11 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 42 records (CARD_TAG 41 + MYTHIC_ABILITY_SCALING_CARD_TAG 1) | `_query_card_tag.py` → 41 cards

## 机制

通用编号数据槽位 4——`TAG_SCRIPT_DATA_NUM_*` 系列（NUM_1 到 NUM_6，共 6 个）的第四个槽位。CardTextBuilder 子类读取此 tag 的值，按各自的公式解读并格式化到卡牌文本中。

消费方式全部为 **GetTag 读取**（无 SetTag 写入）。主要使用者有两个 builder 和一个 TB 卡牌的特殊 UI 逻辑：
- `AlternateCardTextWitheScriptDataCardTextBuilder` 和 `MultiAltTextScriptDataNumsCardTextBuilder`：作为模板占位符 `$4` 的参数替换
- `BattlegroundsTavernSpellCardTextBuilder`：战棋酒馆法术展示时读取，并在 `BuildCardTextInHand(EntityDef)` 中由运行时加成（`TAVERN_SPELL_HEALTH_INCREASE` + `BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH`）动态叠加到展示值
- `CollectionUtils`：佣兵技能升级时检测变化
- `QuestProgressUI`：部分 TB 卡牌中作为任务子种族查找链的一环

NUM_4 在客户端代码中 **只有读取，没有写入**。写入方未在客户端 C# 中发现（推测来自服务端 power 脚本或战棋回合结算）。

### 值的来源

- **主要来源**：dbf（CARD_TAG 表）静态初始值。41 条记录（另加 1 条 MYTHIC_ABILITY_SCALING_CARD_TAG 用于佣兵技能神话缩放，m_tagScaleValue=2）。
- **运行时叠加**：`BattlegroundsTavernSpellCardTextBuilder.BuildCardTextInHand(EntityDef)` 展示时，NUM_4 的 dbf 初始值会叠加 `TAVERN_SPELL_HEALTH_INCREASE` 和 `BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH`，这是展示层的临时计算，不写回 tag。
- **客户端写入**：未在客户端代码中发现 SetTag 调用——所有代码引用均为 GetTag 读取。

### 生命周期

- **初始值**：来自 dbf CARD_TAG 表（41 条，值范围 0~20）。所有记录的 isReferenceTag=0、isPowerKeywordTag=0。
- **对局中写入**：无客户端写入。
- **展示时读取**：`BuildCardTextInHand` / `BuildCardTextInHistory` / `SubstituteScriptDataNums` 中读取。
- **动态叠加**：战棋酒馆法术展示时，dbf 值 + 运行时标签 = 最终展示值（纯展示计算，不写回）。
- **升级对比**：CollectionUtils 中判断佣兵技能升级前后 NUM_4 是否变化。

## 代码引用

### BattlegroundsTavernSpellCardTextBuilder.cs — `BuildCardTextInHand(Entity)`（行 45-61）
```csharp
public override string BuildCardTextInHand(Entity entity)
{
    string text = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
    text = this.GetAlternateTextSubstring(text, entity);
    string text2 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString();
    string text3 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
    string text4 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3).ToString();
    string text5 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_4).ToString();
    string text6 = TextUtils.TryFormat(text, new object[] { text2, text3, text4, text5 });
    return TextUtils.TransformCardText(entity, text6);
}
```
战棋酒馆法术的实体版本文本构建：NUM_1~NUM_4 作为 4 个格式化参数。NUM_4 是第四个（最后一个）参数。

### BattlegroundsTavernSpellCardTextBuilder.cs — `BuildCardTextInHand(EntityDef)`（行 70-116）
```csharp
int num4 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_4);
if (entity != null)
{
    num4 += entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE);
    num4 += entity.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH);
}
// ...
return TextUtils.TransformCardText(TextUtils.TryFormat(text, new object[]
{
    num, num2, num3, num4
}), null);
```
EntityDef 版本在展示时将 NUM_4 的 dbf 值动态叠加生命增加 buff。注意 NUM_3 叠加攻击 buff（`TAVERN_SPELL_ATTACK_INCREASE`）、NUM_4 叠加生命 buff（`TAVERN_SPELL_HEALTH_INCREASE`）——推测在此 builder 的上下文中 NUM_3/NUM_4 通常对应攻击/生命两个属性，但此语义取决于具体卡牌和 Builder 的解读方式。

### AlternateCardTextWitheScriptDataCardTextBuilder.cs — `SubstituteScriptDataNums()`（行 45-65）
```csharp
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
```
NUM_4 作为模板 `$4` 的参数。`$0` 始终为空。

### MultiAltTextScriptDataNumsCardTextBuilder.cs — `SubstituteScriptDataNums()`（行 101-142）
```csharp
// Entity 版本: this.GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_4)
// EntityDef 版本: this.GetTagText(entityDef, GAME_TAG.TAG_SCRIPT_DATA_NUM_4)
```
两个重载均读取 NUM_4。`GetTagText()` 支持 CardDBID 引用类型配置——若通过 `SetTagRefType()` 将 NUM_4 标记为 CardDBID，则解析为卡牌本地化名称。

### CollectionUtils.cs — 佣兵升级变化检测（行 1024-1025）
```csharp
lettuceAbilityModifiedValuesDataModel.IsDescriptionChanging |= (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_4) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.TAG_SCRIPT_DATA_NUM_4));
```
比较佣兵技能升级前后的 NUM_4 值。任一 NUM tag 变化即标记描述已改变。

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
NUM_4 作为实体 ID 查找链的第 4 跳。链从 NUM_1 开始，遇到空实体即终止。

### GAME_TAG.cs — 枚举定义（行 19）
```csharp
TAG_SCRIPT_DATA_NUM_4 = 2919,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 同系列槽位 1——同一 builder 的 `$1` 占位符，BattlegroundsTavernSpell 中配对读取 |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 同系列槽位 2——同一 builder 的 `$2` 占位符，BattlegroundsTavernSpell 中配对读取 |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 同系列槽位 3——同一 builder 的 `$3` 占位符，BattlegroundsTavernSpell 中 NUM_3 管攻击/NUM_4 管生命（成对） |
| TAG_SCRIPT_DATA_NUM_5 | 2920 | 同系列槽位 5——同一 builder 的 `$5` 占位符，QuestProgressUI 中同链 |
| TAG_SCRIPT_DATA_NUM_6 | 2921 | 同系列槽位 6——同一 builder 的 `$6` 占位符，QuestProgressUI 中同链 |
| TAVERN_SPELL_HEALTH_INCREASE | 3990 | BattlegroundsTavernSpell 中运行时值叠加到 NUM_4 展示值 |
| BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH | 4712 | BattlegroundsTavernSpell 中进化附加生命叠加到 NUM_4 展示值 |

## 值语义

**类型**：数值（用途由脚本/系统定义，无固定语义）

| 值范围 | 语义 | 代码依据 |
|--------|------|----------|
| 0 | 未设置/默认值 | CARD_TAG 中 2 条记录为 0 |
| 1-20 | 模板参数值 / 酒馆法术生命属性 | 所有 GetTag 读点，BattlegroundsTavernSpell 中代表生命值分量 |

CARD_TAG 中 41 条记录，值分布：0=2, 1=3, 2=9, 3=1, 4=7, 5=2, 6=4, 10=4, 12=3, 14=2, 16=2, 20=2。所有记录 isReferenceTag=0、isPowerKeywordTag=0。另有 1 条 MYTHIC_ABILITY_SCALING_CARD_TAG 记录（m_tagScaleValue=2，佣兵技能神话缩放）。
