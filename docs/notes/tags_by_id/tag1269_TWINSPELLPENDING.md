# TWINSPELLPENDING (1269)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"TWINSPELLPENDING" 可能与 Twinspell 机制有关——Twinspell 是"双生法术"关键词：使用后不会消耗，而是生成一张临时副本。推测此 tag 标记一张 Twinspell 法术正处于"待使用"的悬垂状态（已施放一次但副本尚未进入手牌）。

客户端无任何 GAME_TAG.TWINSPELLPENDING 引用，dbf 也无记录。此 tag 的行为完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1403）
```csharp
TWINSPELLPENDING = 1269,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TWINSPELL | 1046 | 同机制——Twinspell 关键词本体（推测） |
