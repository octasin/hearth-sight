# TRANSFORMED_FROM_CARD_VISUAL_TYPE (1719)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 89 records (CARD_TAG) | `_query_card_tag.py` → 89 cards

## 机制

TRANSFORMED_FROM_CARD_VISUAL_TYPE 是一个视觉标记 tag，指示卡牌从哪种视觉类型的原卡牌变形而来。它的值作为索引选择变形动画特效。

唯一消费点在 `HistoryManager.PlayBigCardTransformSpell()` 中：从实体读取此 tag 值，作为 `m_TransformSpells` 数组的索引，选择对应的 Spell 播放。若值超出数组范围则回退到索引 0。值 < 0 同样回退到索引 0。

这是一个纯视觉 tag——不参与游戏逻辑判定，只影响 UI 动画表现。值在 dbf 中静态配置（89 张卡牌有此 tag），运行时由客户端直接读取，不需要服务端实时下发。

## 代码引用

### HistoryManager.cs — `PlayBigCardTransformSpell()`（行：2114-2130）

```csharp
private IEnumerator PlayBigCardTransformSpell()
{
	if (this.m_TransformSpells == null || this.m_TransformSpells.Length == 0)
	{
		yield break;
	}
	global::Entity entity = this.m_currentBigCard.GetEntity();
	int num = entity.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD_VISUAL_TYPE);
	if (num < 0 || num >= this.m_TransformSpells.Length)
	{
		num = 0;
	}
	this.m_bigCardTransformSpell = SpellManager.Get().GetSpell(this.m_TransformSpells[num]);
	if (this.m_bigCardTransformSpell == null)
	{
		yield break;
	}
```

唯一消费端代码。在大卡变形动画中，读取 TRANSFORMED_FROM_CARD_VISUAL_TYPE 作为法术特效数组的索引，选择变形动画。边界保护：越界或负数时回退到索引 0。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TRANSFORMED_FROM_CARD | 435 | 可能的配套 tag——标记变形来源卡牌 ID；在 HistoryManager 中相关逻辑附近使用 |

## 值语义

**类型**：数值（枚举式索引）

| 值 | 卡牌数 | 含义 |
|----|--------|------|
| 0 | — | 默认变形特效 / 回退值 |
| 1 | 35 | 第 1 种变形视觉类型 |
| 2 | 48 | 第 2 种变形视觉类型（最常见） |
| 3 | 6 | 第 3 种变形视觉类型（稀有） |

值分布来自 CARD_TAG.json：89 条记录，均为 dbf 静态配置。值 2 最为常见（48 张），值 3 仅有 6 张。无 isReferenceTag 记录——所有 89 条均为直接赋值。

具体每种视觉类型对应什么美术资源（法术特效、动画），需查阅 Unity asset 配置——客户端代码中仅将值作为数组索引，不做语义判断。
