# OPPONENT_SIDE_GHOSTLY (1609)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> **三无 tag**——无代码、无 dbf、无字符串

## 机制

从名称推断：OPPONENT_SIDE_GHOSTLY（"对手一侧幽灵化"）推测为一种视觉效果 tag，用于将对手的棋盘一侧渲染为幽灵/虚幻外观。可能与"幽灵"主题的英雄或随从相关，将对手的随从和英雄显示为半透明或幽灵特效。

客户端 4093 个 .cs 文件中无任何对该 tag 的引用——无 HasTag/GetTag/SetTag 消费代码，也无 enum_only 的 GAME_TAG.X 引用。dbf 也无记录。写入和行为完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：659）
```csharp
OPPONENT_SIDE_GHOSTLY = 1609,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ONE_SIDED_GHOSTLY | 648 | GAME_TAG.cs 中相邻定义（行 657-659），名称模式一致。ONE_SIDED_GHOSTLY 推测为己方幽灵化效果，OPPONENT_SIDE_GHOSTLY 为对手方对应效果 |
