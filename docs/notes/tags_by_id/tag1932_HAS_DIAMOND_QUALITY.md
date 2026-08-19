# HAS_DIAMOND_QUALITY (1932)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 9 files, 12 call sites
> `_query_dbf_tag.py` → 187 records (CARD_TAG.json) | `_query_card_tag.py` → 187 cards

## 机制

标记一张卡牌拥有钻石（Diamond）品质版本。此 tag 在客户端的卡牌品质判定链中起关键作用——如果某卡牌的 PREMIUM tag 值为 DIAMOND 但没有 HAS_DIAMOND_QUALITY tag，客户端会自动将其降级为 SIGNATURE（签名品质）。这是一个防错机制：确保只有真正存在钻石版本的卡牌才以钻石品质展示。

客户端中多子系统使用此 tag：
1. **品质判定**：EntityBase 的 `GetPremiumType()` 在判断实际显示品质时检查此 tag。
2. **收藏初始化**：CollectionManager 在初始化时预加载所有拥有钻石/签名品质 tag 的卡牌数据。
3. **奖励升级路径**：RewardUtils 在计算卡牌品质升级路径时检查此 tag——若某卡牌没有钻石品质，则 DIAMOND 类型的奖励自动降级为 SIGNATURE。
4. **卡组选择画面**：AbsDeckPickerTrayDisplay 使用此 tag 过滤展示。
5. **Actor 名称查找**：ActorNames 使用此 tag 判断卡牌是否应使用钻石 Actor 名称。
6. **相关卡牌展示**：RelatedCardsTray 和 DisplayCardsInTooltip 在展示关联卡牌时检查钻石品质。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 187 条记录，标记所有拥有钻石品质版本的卡牌。

### 生命周期

收藏界面加载和卡牌展示时读取。对局中不变——由 dbf 静态配置。不存在 SetTag 消费代码。

## 代码引用

### EntityBase.cs — `GetPremiumType()` 品质降级（行：167-177）

```csharp
public TAG_PREMIUM GetPremiumType()
{
    TAG_PREMIUM tag_PREMIUM = (TAG_PREMIUM)this.GetTag(GAME_TAG.PREMIUM);
    if (tag_PREMIUM == TAG_PREMIUM.DIAMOND && !this.HasTag(GAME_TAG.HAS_DIAMOND_QUALITY))
    {
        tag_PREMIUM = TAG_PREMIUM.SIGNATURE;
    }
    if (tag_PREMIUM == TAG_PREMIUM.SIGNATURE && !this.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
    {
        tag_PREMIUM = TAG_PREMIUM.GOLDEN;
    }
```

品质判定核心逻辑：PREMIUM=DIAMOND 但无此 tag 的卡牌自动降为 SIGNATURE；类似地，SIGNATURE 但无 HAS_SIGNATURE_QUALITY 的降为 GOLDEN。这构成了三层品质安全网。

### CollectionManager.cs — 收藏初始化预加载（行：3691-3694）

```csharp
List<CardTagDbfRecord> list = GameDbf.CardTag.GetRecords().FindAll(delegate(CardTagDbfRecord record)
{
    GAME_TAG tagId2 = (GAME_TAG)record.TagId;
    return tagId2 == GAME_TAG.HAS_DIAMOND_QUALITY || tagId2 == GAME_TAG.HAS_SIGNATURE_QUALITY;
});
```

收藏管理器初始化时，从全部 CARD_TAG 记录中筛选出拥有钻石或签名品质 tag 的卡牌，用于预分配内存和构建品质索引。

### RewardUtils.cs — 奖励关联卡牌检查（行：3235-3240）

```csharp
bool cardHasTag = GameDbf.GetIndex().GetCardHasTag(relatedCardDbId, GAME_TAG.HAS_SIGNATURE_QUALITY);
bool cardHasTag2 = GameDbf.GetIndex().GetCardHasTag(relatedCardDbId, GAME_TAG.HAS_DIAMOND_QUALITY);
if (!cardHasTag && !cardHasTag2)
{
    card = null;
    return false;
}
```

判断某关联卡牌是否支持钻石或签名品质——若都不支持，该关联卡牌不可用于品质升级。

### RewardUtils.cs — 奖励品质降级（行：3248-3252）

```csharp
if (premium == TAG_PREMIUM.DIAMOND && !GameDbf.GetIndex().GetCardHasTag(relatedCardDbId, GAME_TAG.HAS_DIAMOND_QUALITY))
{
    premium = TAG_PREMIUM.SIGNATURE;
}
```

奖励系统中：若奖励目标为 DIAMOND 品质但目标卡牌无钻石版本，自动降级为 SIGNATURE——防止发出不存在的钻石卡牌奖励。

### GAME_TAG.cs — 枚举定义（行：~2460 附近）

```csharp
HAS_DIAMOND_QUALITY = 1932,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAS_SIGNATURE_QUALITY | — | 并列：相同模式——标记签名品质版本存在。在 GetPremiumType()、CollectionManager 初始化、RewardUtils 中与 HAS_DIAMOND_QUALITY 并列使用 |
| PREMIUM | 12 | 品质判定输入：PREMIUM 设为 DIAMOND，HAS_DIAMOND_QUALITY 验证此品质是否真实存在 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无钻石品质版本——若 PREMIUM=DIAMOND 则自动降级为 SIGNATURE |
| 1 | 拥有钻石品质版本——可正常以 DIAMOND 品质展示和发放奖励 |

### dbf 记录摘要

- **CARD_TAG.json**：187 条记录
- 全部值为 1（布尔标记）
