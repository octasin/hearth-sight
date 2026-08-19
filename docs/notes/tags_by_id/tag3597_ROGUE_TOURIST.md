# ROGUE_TOURIST (3597)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 3 records (CARD_TAG + KEYWORD_TEXT) | `_query_card_tag.py` → 2 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

ROGUE_TOURIST 是"游客"（Tourist）机制的关键词 tag，标记一张卡牌为"潜行者游客"——允许该卡牌的携带者（其他职业的牌手）在构筑套牌时使用来自潜行者职业的卡牌。这是 2024 年"Perils in Paradise"扩展引入的机制。

客户端代码仅通过 `GameUtils.IsClassTouristTag()` 检查一个 GAME_TAG 是否为任意职业的 TOURIST tag（含 ROGUE_TOURIST）。这是一个纯标记判断——tag 存在即表示"该卡牌是 XX 职业的游客"。核心逻辑（构筑时跨职业卡牌过滤、对局中效果触发）由服务端控制，客户端不可得。

dbf 中 2 张卡牌静态携带此 tag（值=1），且有 KEYWORD_TEXT 定义（`GLOBAL_KEYWORD_ROGUE_TOURIST`），提供游戏内的关键词文本显示。

## 代码引用

### GameUtils.cs — `IsClassTouristTag()`（行：3729-3732）
```csharp
public static bool IsClassTouristTag(GAME_TAG gameTag)
{
    return gameTag == GAME_TAG.DEATH_KNIGHT_TOURIST || gameTag == GAME_TAG.DEMON_HUNTER_TOURIST || gameTag == GAME_TAG.DRUID_TOURIST || gameTag == GAME_TAG.HUNTER_TOURIST || gameTag == GAME_TAG.MAGE_TOURIST || gameTag == GAME_TAG.PALADIN_TOURIST || gameTag == GAME_TAG.PRIEST_TOURIST || gameTag == GAME_TAG.ROGUE_TOURIST || gameTag == GAME_TAG.SHAMAN_TOURIST || gameTag == GAME_TAG.WARLOCK_TOURIST || gameTag == GAME_TAG.WARRIOR_TOURIST;
}
```
客户端唯一引用点：判断一个 GAME_TAG 值是否为 11 个职业的 TOURIST tag 之一。ROGUE_TOURIST 与其他 10 个职业的 TOURIST tag 完全对称——它们共用同一个判断逻辑，区别仅在于对应的职业。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | cardId 105682, 110965；值均为 1；isReferenceTag=0 |
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_ROGUE_TOURIST`，文本 `GLOBAL_KEYWORD_ROGUE_TOURIST_TEXT`，tooltip 排序 10005 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|------|---------|
| WARLOCK_TOURIST | 3598 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| DEATH_KNIGHT_TOURIST | 3599 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| SHAMAN_TOURIST | 3600 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| DEMON_HUNTER_TOURIST | 3601 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| PRIEST_TOURIST | 3602 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| HUNTER_TOURIST | 3603 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| WARRIOR_TOURIST | 3604 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| DRUID_TOURIST | 3605 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| MAGE_TOURIST | 3606 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |
| PALADIN_TOURIST | 3607 | 同属 Tourist 标签系列，IsClassTouristTag() 中并列 |

## 值语义

**类型**：布尔（标记）

| 值 | 含义 |
|----|------|
| 0 或缺失 | 非潜行者游客 |
| 1 | 该卡牌为潜行者游客——允许携带者使用潜行者职业卡牌 |

服务端负责构筑过滤和对局逻辑，客户端不可得。
