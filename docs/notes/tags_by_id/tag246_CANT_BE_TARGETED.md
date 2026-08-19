# CANT_BE_TARGETED (246)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 提供最宽泛的"免疫指定"效果。携带此 tag 的实体不能成为任何效果的目标——包括攻击、法术、英雄技能、战吼等所有需要选择目标的操作。与下级 CANT_BE_TARGETED_BY_* 系列 tag 不同，此 tag 是全局级别的免疫指定，覆盖所有指定类型。与 IMMUNE (240) 不同：IMMUNE 额外免疫伤害，CANT_BE_TARGETED 仅免疫被选定为目标。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：905）
```csharp
CANT_BE_TARGETED = 246,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_BE_TARGETED_BY_SPELLS | 311 | 子集——仅免疫法术指定 |
| CANT_BE_TARGETED_BY_HERO_POWERS | 332 | 子集——仅免疫英雄技能指定 |
| CANT_BE_TARGETED_BY_BATTLECRIES | 379 | 子集——仅免疫战吼指定 |
| CANT_BE_ATTACKED | 245 | 子集——仅免疫攻击，此 tag 额外还免疫法术/技能 |
| IMMUNE | 240 | 上位替代——额外免疫所有伤害 |
