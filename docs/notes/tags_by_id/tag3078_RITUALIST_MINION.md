# RITUALIST_MINION (3078)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 28 条记录 (CARD_TAG.json)
> `_query_card_tag.py` → 28 cards

## 机制

dbf 中有 28 条 CARD_TAG 记录，全部值为 1、全部非 isReferenceTag，分布在 28 张不同卡牌上。

从名称推断：RITUALIST_MINION 与"仪式师"（Ritualist）机制相关，推测标记某张卡牌召唤的随从为仪式师随从，或标记仪式师效果的目标随从。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1265）

```csharp
RITUALIST_MINION = 3078,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 28 | 全部值 = 1，全部 isReferenceTag: false，分布在 28 张不同卡牌 |

## 关联 tag

无明确关联 tag。
