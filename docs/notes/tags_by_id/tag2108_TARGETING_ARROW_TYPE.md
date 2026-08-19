# TARGETING_ARROW_TYPE (2108)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 files, 2 call sites
> **🔵 客户端可验证**（GetTag、HasTag 存在）
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards

## 机制

此 tag 覆盖卡牌施放时的目标箭头/准星（targeting arrow / reticle）类型。在标准流程中，卡牌的目标箭头类型由其出牌法术（PlaySpell）的 `m_TargetReticle` 字段决定。但某些卡牌（推测为特殊机制卡牌）通过此 tag 直接指定目标箭头的视觉类型，绕过法术定义。

客户端的消费方在 `TargetReticleManager` 中，位于目标箭头类型判定的优先级链上：

1. 如果游戏开启了"所有目标随机"或有健忘（Forgetful）相关 tag → 使用问号准星（`QuestionMark`）
2. 如果来源实体有 `TARGETING_ARROW_TYPE` tag 且不是攻击箭头（`!isAttackArrow`）→ 将此 tag 的值强转为 `TARGET_RETICLE_TYPE` 枚举，作为准星类型
3. 否则 → 从实体的出牌法术读取默认准星

此 tag 在优先级链中排第二（高于法术默认值，低于随机/健忘标记）。

2 条 CARD_TAG 记录表明有 2 张卡牌通过 dbf 配置了自定义准星类型。值来自 dbf 静态配置。推测由服务端从 dbf 下发。

## 代码引用

### TargetReticleManager.cs — 准星类型判定（行：181-196）
```csharp
		if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALL_TARGETS_RANDOM) || sourceEntity.HasTag(GAME_TAG.FORGETFUL) || sourceEntity.HasTag(GAME_TAG.FORGETFUL_ATTACK_VISUAL))
		{
			this.m_reticleType = TARGET_RETICLE_TYPE.QuestionMark;
		}
		else if (sourceEntity.HasTag(GAME_TAG.TARGETING_ARROW_TYPE) && !isAttackArrow)
		{
			this.m_reticleType = (TARGET_RETICLE_TYPE)sourceEntity.GetTag(GAME_TAG.TARGETING_ARROW_TYPE);
		}
		else
		{
			Spell playSpell = sourceEntity.GetCard().GetPlaySpell(0, true);
			if (playSpell != null)
			{
				this.m_reticleType = playSpell.m_TargetReticle;
			}
```
此 tag 的优先级在随机/健忘标记之下，在法术默认准星之上。仅非攻击箭头（`!isAttackArrow`）时生效。

### GAME_TAG.cs — 枚举定义（行：477）
```csharp
	TARGETING_ARROW_TYPE = 2108,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ALL_TARGETS_RANDOM | 1199 | 优先级更高——此 tag 生效时直接使用问号准星，跳过 TARGETING_ARROW_TYPE |
| FORGETFUL | 1067 | 同样优先于此 tag |

## 值语义

**类型**：枚举（`TARGET_RETICLE_TYPE`）

此 tag 的值被直接强转为 `TARGET_RETICLE_TYPE` 枚举。具体的枚举值定义未在客户端代码中追踪，但由 `(TARGET_RETICLE_TYPE)sourceEntity.GetTag()` 的转换方式可知，tag 值对应此枚举的整数值。

## dbf

2 条 CARD_TAG 记录，表明有 2 张卡牌在 dbf 中配置了自定义目标箭头类型。无 `isReferenceTag` 或 `isPowerKeywordTag` 标记。
