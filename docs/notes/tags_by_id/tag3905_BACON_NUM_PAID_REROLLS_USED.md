# BACON_NUM_PAID_REROLLS_USED (3905)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | **三无 tag**
> `_query_card_tag.py` → 0 cards

## 机制

从名称推断，此 tag 记录酒馆战棋（Battlegrounds，BACON 前缀）中玩家已使用的付费重掷次数。推测为数值型计数器，由服务端在玩家使用付费重掷功能时递增。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1869）
```csharp
BACON_NUM_PAID_REROLLS_USED,
```

## dbf 数据

无任何 dbf 记录——纯运行时计数器。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_NUM_FREE_REROLLS_USED | 3904 | 配对 tag——分别为免费和付费重掷计数。枚举中相邻定义 |
