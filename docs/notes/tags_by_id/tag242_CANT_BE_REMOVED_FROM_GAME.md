# CANT_BE_REMOVED_FROM_GAME (242)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记实体"不能被移出游戏（Remove From Game）"。在炉石中，"移出游戏"与"消灭"不同——被移出游戏的实体不触发亡语、不进入坟场、不可复活。与 CANT_REMOVE_FROM_GAME (224) 的区别在于主被动方向：224 是主动"不能移除"，242 是被动"不能被移除"。与 CANT_BE_DESTROYED (247) 互补：242 防移出游戏，247 防消灭，两者覆盖实体被强制离场的两条主要路径。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：911）
```csharp
CANT_BE_REMOVED_FROM_GAME = 242,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_REMOVE_FROM_GAME | 224 | 主动版本——名称语义相同，主被动方向不同 |
| CANT_BE_DESTROYED | 247 | 互补——242 防移出游戏，247 防消灭，两者覆盖强制离场的两条路径 |
| CANT_BE_SET_ASIDE | 241 | 同为 CANT_BE_* 区域移动防护 tag，枚举中相邻 |
