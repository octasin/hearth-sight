# HAS_DRAG_TO_BUY (2458)

> **Tier 2** / **三无 tag** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录 | `_query_card_tag.py` -> 0 cards

## 机制

三无 tag：无客户端消费代码、无 dbf 记录、无 KEYWORD_TEXT 字符串。从名称推断：此 tag 与酒馆战棋（Battlegrounds）中"拖拽购买"的 UI 交互相关。"DRAG_TO_BUY"暗示玩家可以通过拖拽操作来购买随从，此 tag 标记哪些实体支持拖拽购买行为。推测为酒馆战棋客户端 UI 的交互控制标记，影响鲍勃酒馆中随从的拖拽操作是否启用。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1823）
```csharp
HAS_DRAG_TO_BUY = 2458,
```

## 关联 tag

无明确关联 tag。
