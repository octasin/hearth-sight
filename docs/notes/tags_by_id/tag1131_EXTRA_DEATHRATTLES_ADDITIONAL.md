# EXTRA_DEATHRATTLES_ADDITIONAL (1131)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断："EXTRA_DEATHRATTLES_ADDITIONAL" 推测是"额外亡语——附加次数"标记。与战吼系统（EXTRA_BATTLECRIES_BASE/ADDITIONAL）对称——用于追踪累计的额外亡语触发次数。推测由类似"亡语触发两次"的效果叠加产生。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：277）
```csharp
EXTRA_DEATHRATTLES_ADDITIONAL = 1131,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXTRA_BATTLECRIES_ADDITIONAL | 1126 | 对称系统——战吼额外次数 vs 亡语额外次数（推测） |

无其他明确关联 tag。
