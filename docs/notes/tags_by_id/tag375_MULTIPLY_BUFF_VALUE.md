# MULTIPLY_BUFF_VALUE (375)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 11 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 11 cards

## 机制

从名称推断，此 tag 可能作为倍率乘数应用于 buff 数值的计算。所有 11 条 CARD_TAG 记录的值均为 1，可能是作为标记位而非实际乘数。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1167）
```csharp
MULTIPLY_BUFF_VALUE,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 11 | 所有记录值均为 1，isReferenceTag 均为 0，isPowerKeywordTag 均为 0 |

涉及 11 张不同卡牌（cardId: 45999, 52114, 85282, 86471, 86472, 86473, 86474, 86475, 86479, 56192, 56237）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MULTIPLY_HERO_DAMAGE | 374 | ID 相邻，命名模式一致（MULTIPLY_*_*），同属乘算系数体系。374 作用于英雄伤害而非 buff 数值 |
