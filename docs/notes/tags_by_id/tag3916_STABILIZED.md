# STABILIZED (3916)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | **三无 tag**
> `_query_card_tag.py` → 0 cards

## 机制

从名称推断，此 tag 标记一个实体处于"稳定化（Stabilized）"状态。推测与 UNSTABLE（3917）构成对立关系——可能用于表示随从或效果的不稳定状态已被解除或进入稳定形态。从枚举排列位置看（STABILIZED 与 UNSTABLE 相邻），两者很可能在同一系统中使用。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2191）
```csharp
STABILIZED = 3916,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| UNSTABLE | 3917 | 枚举中相邻，从名称推断为对立状态 |
