# CREATED_AS_ON_PLAY_REPLACEMENT (3882)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

CREATED_AS_ON_PLAY_REPLACEMENT 是一个标记实体是否为"打出时替换创建"的布尔型 tag。当卡牌被打出时如果产生了替换卡牌（如变形、进化等效果），创建出的新实体可能标记此 tag。

在 Card 的 summon spell 逻辑中，当实体有此 tag 时，使用专门的"替换打出"法术特效（`GetBestReplacementWhenPlayedSpell`）而非默认的召唤动画。此检查在 ZoneHand 中的卡牌打出流程中触发。

此 tag 还在其他两个调用点使用（lines 7007, 7676），同样与卡牌打出/替换流程相关。

### 值的来源

推测由服务端在创建替换卡牌时设置。dbf 无记录。

### 生命周期

客户端仅读取。推测值在实体创建后不变。

## 代码引用

### Card.cs — 打出时的法术特效选择（行 4782-4785）

```csharp
if (this.m_zone is ZoneHand)
{
	if (this.m_entity.HasTag(GAME_TAG.GHOSTLY))
	{
		spellType = SpellType.GHOSTLY_SUMMON_IN;
	}
	if (this.m_entity.HasTag(GAME_TAG.CREATED_AS_ON_PLAY_REPLACEMENT))
	{
		spellType = this.GetBestReplacementWhenPlayedSpell(this.m_entity);
	}
}
```

在 ZoneHand 中的卡牌打出流程中，检查 CREATED_AS_ON_PLAY_REPLACEMENT tag。如果存在，使用 `GetBestReplacementWhenPlayedSpell` 获取对应的替换打出特效，而非默认的召唤动画。此逻辑在 GHOSTLY 检查之后执行。

其余两个调用点（lines 7007, 7676）在类似流程中重复相同检查。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| GHOSTLY | 785 | 同一代码块中相邻——GHOSTLY 使用 GHOSTLY_SUMMON_IN 特效，CREATED_AS_ON_PLAY_REPLACEMENT 使用替换打出特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常创建的实体 |
| 1 | 作为打出时替换创建的实体——使用替换打出特效 |

## dbf

无记录。值为运行时标记。
