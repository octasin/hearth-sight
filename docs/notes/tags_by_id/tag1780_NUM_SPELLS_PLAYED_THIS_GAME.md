# NUM_SPELLS_PLAYED_THIS_GAME (1780)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断，此 tag 追踪本局对战中已施放过的法术数量。推测由服务端在对局中维护，每当玩家施放一个法术时递增。可能用于触发某些与法术施放次数相关的卡牌效果。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：333）

```csharp
NUM_SPELLS_PLAYED_THIS_GAME = 1780,
```

## 关联 tag

无明确关联 tag。
