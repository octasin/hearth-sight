# DEPRECATED_TWINSPELL_COPY (1186)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断："DEPRECATED_TWINSPELL_COPY"（已弃用的双生法术复制）标记那些曾经使用旧版双生法术（Twinspell）机制的复制体卡牌。双生法术在使用后会在手牌中生成一张复制——此 tag 的"DEPRECATED"（已弃用）前缀表明它是一个已废弃的标记，可能是旧版 Twinspell 系统迁移到新系统后遗留的 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1401）
```csharp
DEPRECATED_TWINSPELL_COPY = 1186,
```

## 关联 tag

无明确关联 tag。
