# GEARS (1052)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 3 call sites
> `_query_dbf_tag.py` → 5 records (CARD_TAG.json) | `_query_card_tag.py` → 5 cards

## 机制

GEARS 是一个发现/选择机制的视觉样式 tag。标记一张选择来源卡牌应使用"齿轮"主题的 UI 特效来渲染选择界面。

客户端中的消费代码在 ChoiceCardMgr（选择卡牌管理器）中。ChoiceCardMgr 维护了一套按 tag 区分的"特定 tag 选择特效数据"（`m_TagSpecificChoiceEffectData`）映射表。在初始化时，它遍历配置数据，当遇到 `GEARS` tag 时将其对应的选择特效数据（`m_ValueSpellMap[0].m_ChoiceEffectData`）存入 `m_GearsChoiceEffectData`。在运行时，当需要确定选择界面的特效样式时，ChoiceCardMgr 按优先级检查来源卡牌的 tag——若卡牌拥有 GEARS tag，则返回齿轮主题的特效数据。

这个 tag 与 ADAPT (546)、USE_DISCOVER_VISUALS、GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS 等 tag 并列，共同构成 ChoiceCardMgr 中的选择特效样式分发体系。每个 tag 对应一种独特的 UI 视觉主题。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 5 条记录，全部值为 1。

### 生命周期

卡牌的静态属性——对局初始化时由服务端设置，对局中不变。

## 代码引用

### ChoiceCardMgr.cs — `Awake()` 初始化注册（行：24-33）
```csharp
GAME_TAG tag = tagSpecificChoiceEffect.m_Tag;
if (tag <= GAME_TAG.GEARS)
{
    if (tag != GAME_TAG.ADAPT)
    {
        if (tag == GAME_TAG.GEARS)
        {
            if (tagSpecificChoiceEffect.m_ValueSpellMap.Count > 0)
            {
                this.m_GearsChoiceEffectData = 
                    tagSpecificChoiceEffect.m_ValueSpellMap[0].m_ChoiceEffectData;
            }
        }
    }
```
初始化时遍历配置，识别 GEARS tag 并将其对应的 ChoiceEffectData 存入 `m_GearsChoiceEffectData` 字段。这个数据后续用于渲染齿轮主题的选择界面。

### ChoiceCardMgr.cs — 运行时特效查询（行：1649-1652）
```csharp
if (sourceCard.GetEntity().HasTag(GAME_TAG.GEARS))
{
    return this.m_GearsChoiceEffectData;
}
```
在选择界面需要确定渲染特效时，优先检查来源卡牌的 tag。此代码位于一串按优先级排列的 tag 检查链中——GEARS 的优先级高于 DRAGON_DISCOVER 但低于 ADAPT 和 USE_DISCOVER_VISUALS（因其在代码中排在它们之后检查）。

### GAME_TAG.cs — 枚举定义（行：1021）
```csharp
GEARS = 1052,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ADAPT | 546 | 同体系：ChoiceCardMgr 中另一个选择特效样式，在 switch 中与 GEARS 并列（相邻 case 分支） |
| USE_DISCOVER_VISUALS | 1342 | 同体系：发现视觉样式 tag，在运行时特效查询链中优先级高于 GEARS |
| GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS | 1364 | 同体系：巨龙主题发现视觉样式，在运行时特效查询链中优先级低于 GEARS |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 默认——不使用齿轮主题选择特效 |
| 1 | 齿轮主题——选择界面使用 GEARS 对应的 UI 特效数据渲染 |
