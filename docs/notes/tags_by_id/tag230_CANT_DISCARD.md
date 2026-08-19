# CANT_DISCARD (230)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **Tier 2** | 无代码、无 dbf、无字符串

## 机制

从名称推断：此 tag 推测标记**随从无法被弃置（discard）**——阻止弃牌效果作用于具有此 tag 的实体。属于 CANT_* 系列限制 tag 之一。客户端代码不可得，写入和效果判定由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：887）
```csharp
CANT_DISCARD = 230,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_PLAY | 231 | 相邻枚举值（行 885），同为 CANT_* 限制系列 |
| CANT_DRAW | 232 | 相邻枚举值（行 883），同为 CANT_* 限制系列 |
| CANT_ATTACK | 227 | 邻近枚举值（行 889），同为 CANT_* 限制系列 |
| CANT_READY | 225 | 邻近枚举值（行 891），同为 CANT_* 限制系列 |
