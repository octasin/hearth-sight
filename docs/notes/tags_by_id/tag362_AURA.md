# AURA (362)

> **Tier 2** 🔴 纯服务端 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 604 条记录 (CARD_TAG 603 + SUBSET_RULE 1)
> `_query_card_tag.py` → 603 cards

## 机制

从名称推断：AURA（光环）推测标记实体拥有持续影响场上其他实体的光环效果。光环是一种被动区域效果，只要拥有光环的实体在场，其效果就会持续对指定范围内的其他实体生效。

603 张卡牌在 CARD_TAG 中携带此 tag，值均为 1。其中 602 条（99.8%）标记了 `isPowerKeywordTag`——说明光环效果在 Power 脚本层面有关键词级别的处理。另有 1 条 SUBSET_RULE 记录引用此 tag 用于子集划分。

客户端代码不可得——4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。光环的生效和范围判定均由服务端执行。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1141）
```csharp
AURA = 362,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 603 | 全部值为 1，布尔型；isReferenceTag=0；isPowerKeywordTag=602（99.8%） |
| SUBSET_RULE | 1 | 子集规则引用 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OBJECTIVE_AURA | 2329 | 名称关联——同族 AURA 关键词，推测用于目标型光环 |
| PALADIN_AURA | 3429 | 名称关联——同族 AURA 关键词，推测用于圣骑士职业光环 |

以上关联基于 GAME_TAG 枚举中共享"AURA"后缀——客户端代码不可得，无法验证具体交互关系。
