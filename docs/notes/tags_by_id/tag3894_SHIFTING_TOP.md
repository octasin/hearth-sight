# SHIFTING_TOP (3894)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT) | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅有 enum_only 引用（TooltipPanelManager 关键词查找）

## 机制

SHIFTING_TOP 是一个关键词显示标记，属于"变形（Shifting）"关键词系列。当一张卡牌带有此 tag 且是由其他卡牌变形而来（TRANSFORMED_FROM_CARD 非零）时，客户端在 tooltip 面板中显示对应的关键词文本。tag 本身不驱动游戏逻辑——仅用于触发 UI 关键词提示渲染。

代码中通过 `GetKeywordTextKey(tag)` 按 tag ID 查找对应关键词文本——SHIFTING_TOP 与其他四个 Shifting 子类型使用相同的代码分支但各自映射到不同的关键词字符串。从 KEYWORD_TEXT 记录来看，此 tag 对应的文本键为 `GLOBAL_KEYWORD_SHIFTING_TOP_TEXT`（游戏字符串键名，运行时由 `GameStrings.Get()` 解析为本地化文本）。

## 代码引用

### TooltipPanelManager.cs — 关键词提示渲染（行：1968）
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
```

与 SHIFTING_MINION、SHIFTING_WEAPON、SHIFTING_SPELL、SHIFTING 共同组成变形关键词族。代码通过 `GetKeywordTextKey(tag)` 按 tag ID 查找对应关键词文本，无需区分具体是哪个 Shifting 子类型——工具提示面板统一渲染。

### GAME_TAG.cs — 枚举定义（行：2159）
```csharp
SHIFTING_TOP = 3894,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_SHIFTING_TOP_TEXT`，运行时解析为本地化文本 |

此 tag 不在任何卡牌的 CARD_TAG 中（card_tag_count = 0），仅作为关键词定义出现在 KEYWORD_TEXT 中。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHIFTING_MINION | 3891 | 同一变形关键词族，TooltipPanelManager 中并列检查 |
| SHIFTING_WEAPON | 3892 | 同一变形关键词族，TooltipPanelManager 中并列检查 |
| SHIFTING_SPELL | 3893 | 同一变形关键词族，TooltipPanelManager 中并列检查 |
| SHIFTING | 3895 | 同一变形关键词族，通用变形标记 |
| TRANSFORMED_FROM_CARD | — | TooltipPanelManager 中作为前置条件检查 |

## 值语义

**类型**：布尔（推测）

从 TooltipPanelManager 代码模式推断：SHIFTING_TOP 作为 `tag == GAME_TAG.SHIFTING_TOP` 的条件判断使用，与其他 boolean keyword tag 用法一致。值为非零时表示该实体是"变形顶部"类型，触发对应 tooltip 显示。写入方未在客户端代码中——推测由服务端在变形效果结算时设置。
