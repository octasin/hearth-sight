# BACON_PLAYER_MULLIGAN_HERO_BEEN_REROLLED (3906)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | **三无 tag**
> `_query_card_tag.py` → 0 cards

## 机制

从名称推断，此 tag 标记酒馆战棋（Battlegrounds，BACON 前缀）中玩家的英雄在 mulligan 阶段是否已被重掷过（"been rerolled" 为被动完成时）。推测为布尔型标记，用于防止玩家在同一 mulligan 阶段多次重掷英雄。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1871）
```csharp
BACON_PLAYER_MULLIGAN_HERO_BEEN_REROLLED,
```

## dbf 数据

无任何 dbf 记录——纯运行时标记。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_MULLIGAN_HERO_REROLL_ACTIVE | 3914 | 协同工作——ACTIVE 控制重选按钮可用性，BEEN_REROLLED 标记已执行重选 |
| BACON_PREMIUM_FREE_REROLLS | 3901 | 同为酒馆战棋英雄重选系统 tag |
