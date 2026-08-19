# LETTUCE_KEYWORD_CRITICAL_DAMAGE (2219)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 58 条记录 (CARD_TAG 54 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 3)
> `_query_card_tag.py` → 54 cards

## 机制

LETTUCE_KEYWORD_CRITICAL_DAMAGE（"暴击伤害"）是炉石佣兵战纪（Mercenaries）模式的关键词机制。从名称和 dbf 数据推断：在佣兵模式中，佣兵之间存在属性克制关系，克制的攻击会造成"暴击伤害"（双倍伤害）。

dbf 数据显示 54 张卡牌在 CARD_TAG 中配置了此 tag（全部 value=1，布尔型关键词），54 条全部为 isReferenceTag（100%），无一为 isPowerKeywordTag——说明此 tag 始终通过引用关联获得，而非卡牌自身关键词。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_CRITICAL_DAMAGE`，tooltip 初始化顺序 112000。另有 3 条 MODIFIED_LETTUCE_ABILITY_CARD_TAG 记录，为佣兵模式技能的修改引用。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。暴击伤害的计算（属性克制判定、伤害加倍）由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：851）

```csharp
LETTUCE_KEYWORD_CRITICAL_DAMAGE = 2219,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 54 | 全部 value=1（布尔型关键词）；54 条全部为 isReferenceTag（100%），0 条 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_CRITICAL_DAMAGE`，本地化文本键 `GLOBAL_KEYWORD_CRITICAL_DAMAGE_TEXT` |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 3 | 佣兵模式技能修改引用（modifiedLettuceAbilityValueId 85-87） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_KEYWORD_ROOT | 2220 | GAME_TAG.cs 中紧邻的佣兵关键词枚举定义 |
| LETTUCE_BLEED | 2214 | 同族——佣兵模式关键词，枚举定义在附近 |
