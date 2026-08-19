# EXTRA_MINION_BATTLECRIES_BASE (1112)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断："EXTRA_MINION_BATTLECRIES_BASE" 推测是"额外随从战吼"的基础标记——可能表示某效果会让随从的战吼额外触发一次（类似于铜须的效果基底）。"BASE" 后缀暗示这可能是一个基础值/计数器，实际触发次数由此基础值决定。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：269）
```csharp
EXTRA_MINION_BATTLECRIES_BASE = 1112,
```

## 关联 tag

无明确关联 tag。
