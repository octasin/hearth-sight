# LOYALTY (216)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** -- 无代码、无 dbf、无字符串。

## 机制

从名称推断：此 tag 推测与随从的**忠诚度（Loyalty）机制**相关——可能在特定游戏模式（如佣兵战纪 Mercenaries 或冒险模式）中标记随从的忠诚状态。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：961）
```csharp
LOYALTY = 216,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MEGA_WINDFURY | 1207 | 相邻枚举值（行 957） |
| ELUSIVE | 1211 | 相邻枚举值（行 959） |
| DEATHRATTLE | — | 相邻枚举值（行 963） |
