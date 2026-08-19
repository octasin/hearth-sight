# CANT_BE_SILENCED (314)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 96 条记录 (CARD_TAG 96)
> `_query_card_tag.py` → 96 cards

## 机制

从名称推断：CANT_BE_SILENCED（无法被沉默）标记一个实体免疫沉默效果。96 张卡牌在 CARD_TAG 中静态携带此 tag，值均为 1（布尔型）。其中 72 条（75%）标记了 `isPowerKeywordTag`——推测这些卡牌在 Power 脚本层面有关键词级别的"无法被沉默"处理。无 `isReferenceTag` 记录。

客户端代码不可得——4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。沉默的生效/阻止逻辑在服务端执行。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：921）
```csharp
CANT_BE_SILENCED = 314,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 96 | 全部值为 1，布尔型；isReferenceTag=0；isPowerKeywordTag=72（75%） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SILENCE | 339 | 互补——CANT_BE_SILENCED 阻止 SILENCE 效果 |
| CANT_BE_FROZEN | 264 | 同模式——"无法被 X"系列免疫 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 免疫沉默——沉默效果对此实体无效 |
| 0 或未设置 | 可被沉默（默认行为） |
