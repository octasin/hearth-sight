# CANT_BE_TARGETED_BY_OPPONENTS (270)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记实体"不能被对手指定为目标"。携带此 tag 的实体不能被敌方玩家的任何效果选为目标，但友方效果仍可正常指定。与 CANT_BE_TARGETED (246) 不同：246 阻止所有方向（包括友方）的指定，270 仅阻止对手的方向。比 CANT_BE_TARGETED_BY_SPELLS (311) 等细分类 tag 更宽泛：覆盖攻击、法术、英雄技能、战吼等所有对手发起的指定类操作。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：941）
```csharp
CANT_BE_TARGETED_BY_OPPONENTS,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_BE_TARGETED | 246 | 上位完全版——246 阻止所有方向指定，270 仅阻止对手方向 |
| CANT_BE_TARGETED_BY_SPELLS | 311 | 同类子集——仅免疫对手法术指向，比 270 范围窄 |
| CANT_BE_TARGETED_BY_HERO_POWERS | 332 | 同类子集——仅免疫对手英雄技能指向 |
| CANT_BE_TARGETED_BY_BATTLECRIES | 379 | 同类子集——仅免疫对手战吼指向 |
