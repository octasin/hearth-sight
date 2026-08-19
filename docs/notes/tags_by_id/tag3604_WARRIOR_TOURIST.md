# WARRIOR_TOURIST (3604)

> **Tier 1** | `_query_tag_index.py` -- in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` -- 2 records (CARD_TAG 1 + KEYWORD_TEXT 1) | `_query_card_tag.py` -- 1 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

WARRIOR_TOURIST 是一个 Tourist 关键词 tag。从名称和上下文推断，它标记一张卡牌为"战士游客"——推测可通过 Tourist 机制被战士职业使用。客户端仅在 GameUtils.IsClassTouristTag() 中通过 `tag == GAME_TAG.WARRIOR_TOURIST` 模式匹配它，用于判断某个 tag 是否为 Tourist 类型标签。Tourist 机制的具体实现对客户端不可见——IsClassTouristTag() 的上游调用方未在本次代码分析中覆盖。

KEYWORD_TEXT 中有对应的关键词定义（m_ID=314, m_noteDesc="Warrior Tourist", m_name="GLOBAL_KEYWORD_WARRIOR_TOURIST", m_text="GLOBAL_KEYWORD_WARRIOR_TOURIST_TEXT"），提供游戏内的关键词显示文本。

值的写入方未在客户端代码中暴露——推测由服务端根据卡牌所属的 Tourist 职业设置。CARD_TAG 中仅 1 条记录（cardId 106638，值 1），为布尔型标记。

## 代码引用

### GameUtils.cs — `IsClassTouristTag()`（行：3731）

```csharp
public static bool IsClassTouristTag(GAME_TAG gameTag)
{
    return gameTag == GAME_TAG.DEATH_KNIGHT_TOURIST || gameTag == GAME_TAG.DEMON_HUNTER_TOURIST || gameTag == GAME_TAG.DRUID_TOURIST || gameTag == GAME_TAG.HUNTER_TOURIST || gameTag == GAME_TAG.MAGE_TOURIST || gameTag == GAME_TAG.PALADIN_TOURIST || gameTag == GAME_TAG.PRIEST_TOURIST || gameTag == GAME_TAG.ROGUE_TOURIST || gameTag == GAME_TAG.SHAMAN_TOURIST || gameTag == GAME_TAG.WARLOCK_TOURIST || gameTag == GAME_TAG.WARRIOR_TOURIST;
}
```

该函数枚举了全部 11 个职业的 Tourist tag，WARRIOR_TOURIST 是其中之一。消费端通过 tag 相等比较（enum_only 模式）判定是否为 Tourist 类型。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEATH_KNIGHT_TOURIST ~ WARLOCK_TOURIST | 3594-3603, 3605-3606 | 同一 `IsClassTouristTag()` 函数中的全部 Tourist 标签，每个职业一个 |
| DRUID_TOURIST | 3605 | 枚举定义中相邻，同为 Tourist 标签 |
| WARRIOR_TOURIST_LINKED | — | 从名称推测存在关联，但关联方式未在客户端代码中确认 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非 Tourist 卡牌（默认） |
| 1 | 该卡牌是战士 Tourist（可被战士使用） |

CARD_TAG 唯一记录 cardId 106638，值 1。KEYWORD_TEXT 提供关键词显示文本。

## dbf

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId 106638, 值 1 |
| KEYWORD_TEXT | 1 | m_ID=314, 关键词名称 GLOBAL_KEYWORD_WARRIOR_TOURIST |
