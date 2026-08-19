# BACON_BLOOD_GEM_TOOLTIP (1966)

> **Tier 1** 🟡 (部分可见) | `_query_tag_index.py` -> in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` -> 177 records (CARD_TAG 176 + KEYWORD_TEXT 1) | `_query_card_tag.py` -> 176 cards

## 机制

BACON_BLOOD_GEM_TOOLTIP 是酒馆战棋中血宝石（Blood Gem）关键词的 tooltip 标记 tag。在客户端中，`TooltipPanelManager` 为该 tag 提供了特殊处理逻辑——根据当前是否处于购物阶段选择不同的玩家上下文来获取 tooltip 数据。

dbf 中有 176 条 CARD_TAG 记录（全部值 = 1，isReferenceTag），以及 1 条 KEYWORD_TEXT 记录（关键词名称 "GLOBAL_KEYWORD_BLOOD_GEM"）。这表明此 tag 被用于 176 张卡牌上标记其为血宝石相关，驱动 tooltip 显示。

## 代码引用

### TooltipPanelManager.cs — tooltip 处理（行：1533-1547）

```csharp
if (tag == GAME_TAG.BACON_BLOOD_GEM_TOOLTIP)
{
    Player player;
    if (ZoneMgr.Get().IsBattlegroundShoppingPhase())
    {
        player = GameState.Get().GetLocalSidePlayer();
    }
    else
    {
        int controllerId = entityBase.GetControllerId();
        player = GameState.Get().GetPlayer(controllerId);
        if (player == null)
        {
            player = GameState.Get().GetLocalSidePlayer();
        }
```

当 tooltip tag 为 BACON_BLOOD_GEM_TOOLTIP 时，根据游戏阶段选择不同的玩家对象来获取血宝石 tooltip 的显示数据。

### GAME_TAG.cs — 枚举定义

```csharp
BACON_BLOOD_GEM_TOOLTIP = 1966,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 176 | 全部值 = 1, 全部 isReferenceTag；分布在 176 张卡牌上 |
| KEYWORD_TEXT | 1 | m_name = "GLOBAL_KEYWORD_BLOOD_GEM"，m_noteDesc = "Blood Gem" |

KEYWORD_TEXT 中的关键词名称为 `GLOBAL_KEYWORD_BLOOD_GEM`，文本键为 `GLOBAL_KEYWORD_BLOOD_GEM_TEXT`，tooltip 初始化顺序为 93000。具体的 tooltip 文本内容由游戏字符串文件（Strings/）中的本地化文本提供，客户端 C# 代码中不包含文本内容。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BLOOD_GEM | 3771 | 推测为血宝石机制的核心 tag（从名称推断，客户端代码中未确认） |

其他与血宝石机制相关的 tag 未在 index 中找到直接关联。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 该卡牌显示血宝石 tooltip |

dbf 中 176 条记录全部值为 1，符合 isReferenceTag 模式——仅作为一个标记存在，值的语义为"是/否显示血宝石 tooltip"。
