# PALADIN_AURA (3429)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 14 records (CARD_TAG 14) | `_query_card_tag.py` → 14 cards

## 机制

从 dbf 数据可知：CARD_TAG 中 14 条记录，全部值=1，全部 isReferenceTag=0。游戏字符串（GLOBAL.txt）中未找到此 tag 的文本定义。

从名称推断：PALADIN_AURA 是圣骑士职业专属光环（Aura）效果的标记 tag，可能用于服务端识别哪些卡牌提供圣骑士光环效果。与 AURA (362) 和 OBJECTIVE_AURA (2329) 同属光环 tag 家族——三者命名 pattern 一致（`{范畴}_AURA`），推测存在类型层级关系（通用光环 / 目标光环 / 圣骑士光环），但客户端代码不可得，无法验证具体分工。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1015）
```csharp
PALADIN_AURA = 3429,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 14 | 全部值=1，全部 isReferenceTag=0，isPowerKeywordTag=0 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| AURA | 362 | 同属光环类 tag——通用光环 marker，可能是 PALADIN_AURA 的超类 |
| OBJECTIVE_AURA | 2329 | 同属光环类 tag——可能与任务/目标相关 |
