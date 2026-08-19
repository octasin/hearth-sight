# BACON_PUTRICIDES_CREATION_TOOLTIP (2875)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG 1 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 1 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是酒馆战棋（Bacon = Battlegrounds 开发代号）中"普崔塞德的创造"提示标记。根据游戏字符串定义，文本为"Cannot be tripled"（不能三连）。

此 tag 标记普崔塞德教授的英雄技能创造出的随从，告知玩家这些创造物无法通过三连（Triple）升级。dbf 中仅有 1 条记录（cardId 97817，值=1），推测是模板卡牌上的预设配置。

写入方未在客户端代码中——推测由服务端在英雄技能触发时动态设置。客户端消费代码（如何将 tag 值转化为 tooltip 显示）不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1755）
```csharp
// Token: 0x04010CE4 RID: 68836
BACON_PUTRICIDES_CREATION_TOOLTIP = 2875,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId 97817，值=1，`isReferenceTag=0` |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_BACON_PUTRICIDESCREATION` / `GLOBAL_KEYWORD_BACON_PUTRICIDESCREATION_TEXT`——"Putricide's Creation" / "Cannot be tripled." |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_REBORN_TOOLTIP | 2870 | 同为酒馆战棋提示类 tag（BACON_*_TOOLTIP 命名模式），ID 相邻区域（2870/2875） |
