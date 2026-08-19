# DEATHBLOW (2185)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 198 条记录 (CARD_TAG 185 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 12)
> `_query_card_tag.py` → 185 cards

## 机制

DEATHBLOW（"致命一击"）是炉石佣兵战纪（Mercenaries）模式的关键词机制。从名称和 dbf 数据推断：具有 DEATHBLOW 的技能在造成致命伤害（恰好消灭目标）时触发额外效果——类似于标准模式的 HONORABLE_KILL 机制，但应用于佣兵模式。

dbf 数据显示 185 张卡牌在 CARD_TAG 中配置了此 tag（全部 value=1，布尔型关键词），其中 165 条为 isReferenceTag（89%），77 条为 isPowerKeywordTag（42%）。部分记录同时标记了 isReferenceTag 和 isPowerKeywordTag，说明此关键词既可通过卡牌自身拥有，也可通过引用传递。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_DEATHBLOW`。另有 12 条 MODIFIED_LETTUCE_ABILITY_CARD_TAG 记录，确认为佣兵模式技能的修改引用。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。伤害计算和目标消灭判断逻辑由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：847）

```csharp
DEATHBLOW = 2185,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 185 | 全部 value=1（布尔型关键词）；165 条 isReferenceTag，77 条 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_DEATHBLOW`，本地化文本键 `GLOBAL_KEYWORD_DEATHBLOW_TEXT`，tooltip 初始化顺序 110000 |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 12 | 佣兵模式（Lettuce）技能修改引用——关联 modifiedLettuceAbilityValueId 720-723, 378, 536-538, 896-898, 900 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HONORABLE_KILL | 1920 | 机制相似——标准模式的"荣誉消灭"关键词（造成恰好等于目标生命值的伤害并将其消灭时触发奖励） |
