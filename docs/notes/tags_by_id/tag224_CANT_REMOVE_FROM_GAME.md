# CANT_REMOVE_FROM_GAME (224)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记随从"不能被移出游戏"。在炉石中，"移出游戏"（Remove from Game）是一种特殊的移除效果，与"消灭"（Destroy）不同——被移出游戏的随从不触发亡语、不进入坟场，也不可复活。携带此 tag 的随从无法被此类效果影响。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：893）
```csharp
CANT_REMOVE_FROM_GAME = 224,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_READY | 225 | 同为 CANT_* 限制类 tag，枚举中相邻 |
| CANT_ATTACK | 227 | 同为 CANT_* 限制类 tag，枚举中相邻 |
