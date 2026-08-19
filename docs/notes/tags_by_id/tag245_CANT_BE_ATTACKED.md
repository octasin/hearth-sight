# CANT_BE_ATTACKED (245)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记实体"不能被攻击"。携带此 tag 的实体不能成为敌方随从或英雄的攻击目标。与 STEALTH (191) 不同：潜行受伤害后失效且也阻止效果指定，CANT_BE_ATTACKED 仅阻止攻击、不阻止法术/技能指定，且只要 tag 存在就持续生效。与 CANT_BE_TARGETED (246) 不同：246 同时阻止攻击和效果指定，范围更宽。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：907）
```csharp
CANT_BE_ATTACKED = 245,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_ATTACK | 227 | 互补——227 阻止发动攻击（攻击方），245 阻止被攻击（防守方） |
| CANT_BE_TARGETED | 246 | 上位替代——246 同时阻止攻击和效果指定，枚举中相邻 |
| CANT_BE_TARGETED_BY_SPELLS | 311 | 同族——细分免疫类型，仅阻止法术指定，不影响攻击 |
| CANT_BE_TARGETED_BY_HERO_POWERS | 332 | 同族——仅阻止英雄技能指定 |
| CANT_BE_TARGETED_BY_BATTLECRIES | 379 | 同族——仅阻止战吼指定 |
