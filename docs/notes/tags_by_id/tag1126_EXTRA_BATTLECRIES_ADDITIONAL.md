# EXTRA_BATTLECRIES_ADDITIONAL (1126)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断："EXTRA_BATTLECRIES_ADDITIONAL" 推测是"额外战吼——附加次数"标记。与 EXTRA_MINION_BATTLECRIES_BASE (1112) 配合使用：BASE 提供基础值，ADDITIONAL 提供额外增益。推测用于追踪累计的额外战吼触发次数（如通过多张铜须类效果叠加）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：271）
```csharp
EXTRA_BATTLECRIES_ADDITIONAL = 1126,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXTRA_MINION_BATTLECRIES_BASE | 1112 | 同一系统——BASE 提供基础触发次数，ADDITIONAL 提供增益叠加（推测） |

无其他明确关联 tag。
