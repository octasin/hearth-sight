# BACON_BUY_BUDDY_2 (2938)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 record (KEYWORD_TEXT 1) | `_query_card_tag.py` → 0 cards

## 机制

从 dbf 数据可知：KEYWORD_TEXT 中此 tag 的关键词文本键为 `GLOBAL_KEYWORD_BACON_BUY_BUDDY_2`（游戏内显示 "Get 2 Buddies"）。CARD_TAG 中无记录，说明此 tag 不存在于任何 dbf 卡牌预设中，为纯运行时 tag。

从名称推断：BACON_BUY_BUDDY_2 是 BACON_BUY_BUDDY (2937) 的配对 tag——BACON_BUY_BUDDY 标记"获取 1 个伙伴"，BACON_BUY_BUDDY_2 标记"获取 2 个伙伴"。推测在酒馆战棋对局的特定回合由服务端动态设置。客户端代码不可得，写入由服务端控制。

此 tag 不在任何卡牌的 CARD_TAG 中，但出现在 KEYWORD_TEXT 中——说明游戏有为此机制准备关键词文本提示，但通过运行时 tag 而非 dbf 预设来标记。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：551）
```csharp
BACON_BUY_BUDDY_2,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词文本键 GLOBAL_KEYWORD_BACON_BUY_BUDDY_2，tooltip 排序 56000 |

CARD_TAG 中无记录——此 tag 不在任何卡牌的 dbf 预设中。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BUY_BUDDY | 2937 | 配对 tag——标记获取 1 个伙伴，枚举中紧邻 |
