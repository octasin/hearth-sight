# VULNERABLE (2180)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

## 机制

从名称推断：VULNERABLE（"易伤"）可能是一个标记实体处于"易伤"状态的 tag——处于此状态的随从可能受到额外伤害，或无法正常防御。该 tag 在客户端 4093 个 .cs 文件中无任何 HasTag/GetTag/SetTag/HasCardTag 调用，dbf 中无任何记录（无 CARD_TAG、无 KEYWORD_TEXT、无 SUBSET_RULE）。此 tag 在游戏中不可观测，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1949）

```csharp
VULNERABLE,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ROOTED | 2179 | GAME_TAG.cs 中相邻枚举定义——ROOTED = 2179 与 VULNERABLE = 2180 相邻 |
