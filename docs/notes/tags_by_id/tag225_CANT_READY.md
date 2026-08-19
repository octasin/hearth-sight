# CANT_READY (225)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记随从"不能被就绪（Ready）"。在炉石中，随从攻击后进入 exhausted（横置）状态，每个己方回合开始时自动就绪。携带此 tag 的随从无法从 exhausted 状态恢复到可行动状态。与 FROZEN (260) 不同：冻结在失去下一次攻击机会后自动解除；CANT_READY 只要 tag 存在就持续阻止就绪。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：891）
```csharp
CANT_READY = 225,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXHAUSTED | 43 | 就绪（Ready）的相反状态——exhausted 的随从需要就绪才能行动 |
| TAUNT_READY | 306 | READY 系列 tag——标记嘲讽随从的就绪状态 |
| STEALTH_READY | 307 | READY 系列 tag——标记潜行随从的就绪状态 |
