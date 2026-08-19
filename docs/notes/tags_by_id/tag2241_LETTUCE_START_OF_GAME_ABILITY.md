# LETTUCE_START_OF_GAME_ABILITY (2241)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 59 records (CARD_TAG) | `_query_card_tag.py` → 59 cards
> 🔵 客户端可验证

## 机制

LETTUCE_START_OF_GAME_ABILITY 是一个布尔标记，指示佣兵模式中的某项能力为"开局触发"能力（与被动能力 LETTUCE_PASSIVE_ABILITY 并列）。客户端在能力 UI 组件（LettuceAbilityActor）中使用此 tag 区分被动/开局能力与主动技能——被动和开局能力可能共享相同的 UI 展示逻辑。

具体消费方式：`AbilityIsPassiveOrStartOfGame()` 方法检查实体或 EntityDef 是否有 LETTUCE_PASSIVE_ABILITY 或 LETTUCE_START_OF_GAME_ABILITY tag——任一为 true 即视为被动/开局类能力。

59 张卡牌在 CARD_TAG 中标记了此 tag。

## 代码引用

### LettuceAbilityActor.cs — `AbilityIsPassiveOrStartOfGame()` (行: 93)

```csharp
private bool AbilityIsPassiveOrStartOfGame()
{
	return (this.m_entityDef != null && (this.m_entityDef.HasTag(GAME_TAG.LETTUCE_PASSIVE_ABILITY) || this.m_entityDef.HasTag(GAME_TAG.LETTUCE_START_OF_GAME_ABILITY))) || (this.m_entity != null && (this.m_entity.HasTag(GAME_TAG.LETTUCE_PASSIVE_ABILITY) || this.m_entity.HasTag(GAME_TAG.LETTUCE_START_OF_GAME_ABILITY)));
}
```

唯一消费点。同时检查 EntityDef 和运行时 Entity 是否带有此 tag 或 LETTUCE_PASSIVE_ABILITY。两者并列判断——标记为开局能力的实体与被动能力走相同的代码路径。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_PASSIVE_ABILITY | 2242 | 与 LETTUCE_START_OF_GAME_ABILITY 并列检查——两者共同定义"被动或开局"类型的能力 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 普通主动技能 |
| 非零 (1) | 开局触发能力——与被动能力共享 UI 展示逻辑 |

59 张卡牌在 CARD_TAG 中设置了此 tag。

## dbf

59 条 CARD_TAG 记录。tag 值在 dbf 中为静态配置。
