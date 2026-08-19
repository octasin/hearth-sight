# REAL_TIME_TRANSFORM (859)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 () | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：REAL_TIME_TRANSFORM（实时变形）推测用于标记一个正在执行实时变形的实体。在炉石中，"实时"（real-time）通常指不经过服务端完整确认的客户端预测性状态更新——此 tag 可能用于客户端即时响应变形效果而无需等待服务端回合。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义

```csharp
REAL_TIME_TRANSFORM = 859,
```

## 关联 tag

从命名模式推断的潜在关联：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TRANSFORMED_FROM_CARD | — | 推测变形系统可能涉及来源卡牌标记（从命名模式推断） |

其他关联无法从客户端代码确认。
