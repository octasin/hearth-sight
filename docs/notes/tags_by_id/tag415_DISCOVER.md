# DISCOVER (415)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 818 条记录 (CARD_TAG.json, KEYWORD_TEXT.json, SUBSET_RULE.json) | `_query_card_tag.py` → 813 cards

## 机制

从名称推断，此 tag 标记卡牌具有"发现"（Discover）效果。"发现"是一种游戏机制，允许玩家从随机 3 张卡牌中选择 1 张加入手牌。KEYWORD_TEXT 中有关键词定义（`GLOBAL_KEYWORD_DISCOVER`），说明这是游戏内的正式关键词。CARD_TAG 中有 813 条记录（覆盖 813 张不同卡牌），SUBSET_RULE 中有 4 条规则记录。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1231）
```csharp
DISCOVER,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 813 | 813 张不同卡牌，所有记录值均为 1。其中 245 条 isReferenceTag、53 条 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_DISCOVER`，文本引用 `GLOBAL_KEYWORD_DISCOVER_TEXT` |
| SUBSET_RULE | 4 | 4 条子集规则记录，均设置 m_tagId=415、m_minValue=1、m_maxValue=1 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| USE_DISCOVER_VISUALS | 1342 | 控制发现效果视觉表现的 tag，与 DISCOVER 搭配使用 |
| SHOW_DISCOVER_FROM_DECK | 1816 | 控制"从牌库中发现"类效果的显示行为 |
