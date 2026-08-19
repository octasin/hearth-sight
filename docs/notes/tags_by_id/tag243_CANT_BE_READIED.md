# CANT_BE_READIED (243)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记实体"不能被就绪（Readied）"。在炉石中，随从攻击后进入 exhausted 状态（EXHAUSTED tag 43），正常情况下每个己方回合开始时自动就绪，某些卡牌效果也可以主动将实体变为就绪状态。携带此 tag 的实体无法被效果就绪，仅能通过回合开始的正常自动重置恢复。与 CANT_READY (225) 的区别在于主被动方向：225 是主动"不能就绪"，243 是被动"不能被就绪"。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：909）
```csharp
CANT_BE_READIED = 243,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_READY | 225 | 主动版本——名称语义相同，主被动方向不同 |
| EXHAUSTED | 43 | 标记实体当前处于已消耗状态——CANT_BE_READIED 阻止从此状态效果恢复 |
