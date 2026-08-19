# CANT_BE_HEALED (239)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记实体"不能被治疗"。携带此 tag 的实体，任何恢复生命值的效果对其无效。与 IMMUNE (240) 的区别：IMMUNE 同时阻止伤害和治疗，CANT_BE_HEALED 作用范围更窄，仅限制治疗。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：917）
```csharp
CANT_BE_HEALED = 239,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMUNE | 240 | 上位替代——免疫实体同时免疫伤害和治疗，枚举中相邻 |
| HEALING_DOES_DAMAGE | 326 | 治疗反转为伤害——与禁止治疗互补的治疗修改机制 |
| AFFECTED_BY_HEALING_DOES_DAMAGE | 1118 | 标记受"治疗转伤害"效果影响的实体 |
