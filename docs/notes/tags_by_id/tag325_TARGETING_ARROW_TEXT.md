# TARGETING_ARROW_TEXT (325)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

> **三无 tag**：无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：TARGETING_ARROW_TEXT（目标箭头文本）推测为存储目标选择箭头上的显示文本。当玩家使用需要选择目标的卡牌时，游戏显示从卡牌指向潜在目标的箭头，此 tag 可能控制箭头上额外显示的文本内容。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：421）
```csharp
TARGETING_ARROW_TEXT = 325,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TARGETING_ARROW_TYPE | 2108 | 命名模式一致——推测共同控制目标箭头的视觉样式和文本内容 |
