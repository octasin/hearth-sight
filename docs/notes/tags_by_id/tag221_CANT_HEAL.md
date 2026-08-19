# CANT_HEAL (221)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** -- 无代码、无 dbf、无字符串。

## 机制

从名称推断：此 tag 推测标记**随从无法被治疗**——阻止所有治疗效果作用于具有此 tag 的实体。属于 CANT_* 系列限制 tag 之一（CANT_ATTACK、CANT_DRAW、CANT_DISCARD 等）。客户端代码不可得，写入和效果判定由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：899）
```csharp
CANT_HEAL = 221,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_DAMAGE | 222 | 相邻枚举值（行 897），同为 CANT_* 限制系列 |
| CANT_SET_ASIDE | 223 | 相邻枚举值（行 895），同为 CANT_* 限制系列 |
| CANT_TRIGGER_DEATHRATTLE | 1831 | 相邻枚举值（行 901），同为 CANT_* 限制系列 |
| CANT_BE_DESTROYED | 247 | 邻近枚举值，同为 CANT_* 限制系列 |
