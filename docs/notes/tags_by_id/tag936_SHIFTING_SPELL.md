# SHIFTING_SPELL (936)

> **Tier 1** | `_query_tag_index.py` -- in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` -- 2 records (CARD_TAG 1 + KEYWORD_TEXT 1) | `_query_card_tag.py` -- 1 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

SHIFTING_SPELL 是一个纯视觉关键词标记 tag。客户端在 TooltipPanelManager 中用它来判断是否对变形后的法术牌显示"Shifting"关键词提示文本。该 tag 本身不驱动任何游戏逻辑——它只影响卡牌 tooltip 的渲染。

TooltipPanelManager 在 tooltip 渲染时检测 SHIFTING_SPELL：它首先检查同一 entity 的 TRANSFORMED_FROM_CARD 是否非零，确认这是一张变形后的牌，然后通过 `GameStrings.GetKeywordTextKey(tag)` 获取 SHIFTING_SPELL 对应的本地化关键词文本（文本键为 `GLOBAL_KEYWORD_SHIFTING_SPELL_TEXT`）来渲染 tooltip。当变形来源是特定卡牌（102614）时，还会追加额外的隐身提示文本。

值的写入方未在客户端代码中暴露——推测由服务端在卡牌变形时设置。消费端通过 `tag == GAME_TAG.SHIFTING_SPELL` 模式匹配 tag 本身（而非读取 tag 值）来判断是否需要显示关键词；dbf 中唯一记录的值 1 符合布尔型 tag 的使用模式。

## 代码引用

### TooltipPanelManager.cs — tooltip 关键词渲染（行：1968）

```csharp
if (tag == GAME_TAG.SHIFTING_MINION || tag == GAME_TAG.SHIFTING_WEAPON || tag == GAME_TAG.SHIFTING_SPELL || tag == GAME_TAG.SHIFTING_TOP || tag == GAME_TAG.SHIFTING)
{
    int tag8 = entityBase.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD);
    if (tag8 == 0)
    {
        return false;
    }
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag8, true);
    string text10 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
    if (tag8 == 102614)
    {
        text10 = text10 + " " + GameStrings.Get("GLOBAL_KEYWORD_SHIFTING_ADDS_STEALTH_TEXT");
    }
```

该代码块在 tooltip 渲染逻辑中统一处理所有 SHIFTING_* tag。当 tag 匹配任一 SHIFTING 变体时：
1. 检查 `TRANSFORMED_FROM_CARD` 是否非零（确认这是一张变形后的牌）
2. 获取变形前卡牌的 EntityDef
3. 通过 `GetKeywordTextKey` 获取该 tag 对应的本地化关键词文本
4. 特殊卡牌（如 102614）追加额外提示文本

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHIFTING_MINION | 934 | 同一 tooltip 渲染分支，针对随从的 Shifting 关键词 |
| SHIFTING_WEAPON | 935 | 同一 tooltip 渲染分支，针对武器的 Shifting 关键词 |
| SHIFTING_TOP | 933 | 同一 tooltip 渲染分支，针对牌库顶的 Shifting 关键词 |
| SHIFTING | 932 | 同一 tooltip 渲染分支，通用 Shifting 关键词 |
| TRANSFORMED_FROM_CARD | 817 | SHIFTING_SPELL 的 tooltip 显示依赖此 tag 非零 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未标记 Shifting 关键词（默认） |
| 1 | 该法术牌需显示 Shifting 关键词提示 |

## dbf

CARD_TAG 中仅 1 条记录（cardId 101422，值 1），KEYWORD_TEXT 中 1 条记录（m_ID=63，文本键 GLOBAL_KEYWORD_SHIFTING_SPELL_TEXT）。该 tag 主要是运行时标记，dbf 静态配置极少。
