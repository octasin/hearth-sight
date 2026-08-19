# MINION_IN_HAND_BUFF (845)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 () | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：MINION_IN_HAND_BUFF（手牌随从 buff）推测用于标记或控制手牌中随从获得的增益效果。可能与某些卡牌的"手牌中的随从获得 +X/+Y"类效果相关。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义

```csharp
MINION_IN_HAND_BUFF = 845,
```

## 关联 tag

从命名模式推断的潜在关联：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAND_BUFF | — | 推测此 tag 为手牌 buff 系统的细分标记，可能控制 buff 仅对随从生效（从命名模式推断） |

其他关联无法从客户端代码确认。
