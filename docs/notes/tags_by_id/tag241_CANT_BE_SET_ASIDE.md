# CANT_BE_SET_ASIDE (241)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记实体"不能被移入暂存区（SETASIDE zone）"。SETASIDE 是炉石的内部隐藏区域，用于存放处于临时或中间状态的实体。携带此 tag 的实体无法被任何效果移入 SETASIDE 区域，始终保持在当前区域。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：913）
```csharp
CANT_BE_SET_ASIDE = 241,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_BE_REMOVED_FROM_GAME | 242 | 同为 CANT_BE_* 区域移动防护 tag——241 防暂存，242 防移出游戏，枚举中相邻 |
| IMMUNE | 240 | 相邻枚举定义，同为防护类 tag。IMMUNE 是综合防护，此 tag 仅限区域移动 |
