# LETTUCE_KEYWORD_HEALING_POWER (2434)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 34 条记录 (CARD_TAG 33 + KEYWORD_TEXT 1)
> `_query_card_tag.py` → 33 cards

## 机制

LETTUCE_KEYWORD_HEALING_POWER（"治疗强度"）是炉石佣兵战纪（Mercenaries）模式的关键词机制。从名称和 dbf 数据推断：具有此关键词的佣兵技能在提供治疗时，治疗量受到"治疗强度"属性的加成——类似于标准模式中的"法术伤害"（Spellpower）影响法术伤害量的机制，HEALING_POWER 影响治疗技能的治疗量。

dbf 数据显示 33 张卡牌在 CARD_TAG 中配置了此 tag（全部 value=1，布尔型关键词），33 条全部为 isReferenceTag（100%），无一为 isPowerKeywordTag——说明此 tag 始终通过引用关联获得。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_HEALING_POWER`，备注 "Heal Power"，tooltip 初始化顺序 121000。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。治疗强度对治疗量的加成计算由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：867）

```csharp
LETTUCE_KEYWORD_HEALING_POWER = 2434,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 33 | 全部 value=1（布尔型关键词）；33 条全部为 isReferenceTag（100%），0 条 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_HEALING_POWER`，本地化文本键 `GLOBAL_KEYWORD_HEALING_POWER_TEXT`，备注 "Heal Power" |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_KEYWORD_CRITICAL_DAMAGE | 2219 | 同族——佣兵模式战斗相关关键词，枚举定义在附近 |
