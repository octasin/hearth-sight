# PALADIN_TOURIST (3607)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 1 card

## 机制

PALADIN_TOURIST 是"游客"关键词 tag。标记一张卡牌为圣骑士（Paladin）职业的游客牌——圣骑士玩家将其加入套牌后，可以额外携带该游客牌关联的另一职业卡牌（Perils in Paradise 扩展包"游客"机制，从名称和游戏机制推断）。

客户端代码中仅在 `GameUtils.IsClassTouristTag()` 中使用——与其他 10 个职业的 TOURIST tag 一起被检查是否为"游客 tag"。此方法被 `TooltipPanelManager` 调用，用于显示关键词提示面板和"不兼容游客"提示。写入方和实际套牌构建逻辑由服务端控制，客户端代码未暴露。

### 值的来源

dbf 静态配置。1 张卡牌在 `CARD_TAG.json` 中有此 tag（值 1，布尔真）。另有 1 条 `KEYWORD_TEXT.json` 记录定义关键词文本（`GLOBAL_KEYWORD_PALADIN_TOURIST`）。

## 代码引用

### GameUtils.cs — `IsClassTouristTag()`（行：3729-3731）

```csharp
public static bool IsClassTouristTag(GAME_TAG gameTag)
{
    return gameTag == GAME_TAG.DEATH_KNIGHT_TOURIST || gameTag == GAME_TAG.DEMON_HUNTER_TOURIST
        || gameTag == GAME_TAG.DRUID_TOURIST || gameTag == GAME_TAG.HUNTER_TOURIST
        || gameTag == GAME_TAG.MAGE_TOURIST || gameTag == GAME_TAG.PALADIN_TOURIST
        || gameTag == GAME_TAG.PRIEST_TOURIST || gameTag == GAME_TAG.ROGUE_TOURIST
        || gameTag == GAME_TAG.SHAMAN_TOURIST || gameTag == GAME_TAG.WARLOCK_TOURIST
        || gameTag == GAME_TAG.WARRIOR_TOURIST;
}
```

判断一个 GAME_TAG 是否为 11 个职业游客 tag 之一。

### TooltipPanelManager.cs — 关键词提示（行：1442-1445）

```csharp
if (flag && GameUtils.IsClassTouristTag(tag))
{
    this.ShowIncompatibleTouristPanelIfNecessary(mainEntityBaseForKeyword);
}
```

在关键词提示面板中，当处理到游客 tag 时，检查是否需要显示"不兼容游客"提示。

### GAME_TAG.cs — 枚举定义（行：2157）

```csharp
PALADIN_TOURIST = 3607,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| WARRIOR_TOURIST | 3604 | 同为 IsClassTouristTag() 中的 11 个职业游客 tag |
| DRUID_TOURIST | 3605 | 同上 |
| MAGE_TOURIST | 3606 | 同上 |
| 其余 7 个 TOURIST tag | 3597-3603 | 同上（见 WARRIOR_TOURIST 文档完整列表） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非圣骑士游客牌 |
| 1 | 圣骑士游客牌——允许圣骑士套牌携带关联职业卡牌 |

**dbf**：CARD_TAG.json 1 条记录（值 1，卡牌 107187）。KEYWORD_TEXT.json 1 条记录（`GLOBAL_KEYWORD_PALADIN_TOURIST`）。
