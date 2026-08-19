# TAG_ONE_TURN_EFFECT (338)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 418 条记录 (CARD_TAG 418)
> `_query_card_tag.py` → 418 cards

## 机制

从名称推断：TAG_ONE_TURN_EFFECT（一回合效果标记）推测用于标记实体上存在仅持续一回合的临时效果。当随从获得"本回合 +2 攻击力"之类只持续本回合的 buff 时，推测服务端设置此 tag，在回合结束时用于识别并清理这些临时效果。

418 张卡牌在 CARD_TAG 中携带此 tag，值均为 1。全部 418 条标记了 `isPowerKeywordTag`——说明这些卡牌的"一回合效果"在 Power 脚本层面有关键词级别的处理。

客户端代码不可得——4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。值设置和回合结束清理均由服务端执行。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：743）
```csharp
TAG_ONE_TURN_EFFECT = 338,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 418 | 全部值为 1，布尔型；isReferenceTag=0；isPowerKeywordTag=418（100%） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_TURNS_IN_PLAY | 271 | 互补——271 记录实体在场上存活的持久回合数，338 标记临时效果的短期生命周期 |
