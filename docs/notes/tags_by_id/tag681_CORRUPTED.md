# CORRUPTED (681)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 () | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：CORRUPTED（腐化）可能用于标记已被腐化机制影响的实体。客户端代码不可得，写入由服务端控制。无 dbf 记录表明此 tag 不是通过卡牌静态配置的。

## 代码引用

### GAME_TAG.cs — 枚举定义（行 1327）

```csharp
CORRUPTED = 681,
```

## 关联 tag

从名称推断，可能与腐化机制的关联 tag 有交互：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CORRUPT | — | 推测为腐化状态的前置或并行标记（从命名模式推断） |

其他关联无法从客户端代码确认。
