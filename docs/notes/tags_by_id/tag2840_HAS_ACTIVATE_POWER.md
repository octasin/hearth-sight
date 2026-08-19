# HAS_ACTIVATE_POWER (2840)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 5 records (CARD_TAG.json) | `_query_card_tag.py` → 5 cards
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

HAS_ACTIVATE_POWER 标记一个卡牌按钮（card button）实体是否拥有"激活"（Activate）技能。这是一个 UI 控制 tag——影响卡牌费用文本的显示/隐藏和 mana gem 的渲染。

客户端在 `Actor.cs` 中两处消费此 tag：

1. **UpdateCostTextMesh（行 2752）**：在判断是否隐藏费用文本时使用。条件为：`entity.IsCardButton() && entity.HasTriggerVisual() && (!IsBattlegrounds() || !HasTag(HAS_ACTIVATE_POWER))`——酒馆战棋中，如果有此 tag 则即使在 IsCardButton+HasTriggerVisual 条件下也不隐藏费用。

2. **UpdateCostTextMesh 另一处（行 3621）**：在更新费用颜色后，再次使用相同的条件判断 `bool flag`——用于后续逻辑（如 BACON_OVERRIDE_BG_COST 检查）。

语义：在酒馆战棋中，拥有 Activate 技能的卡牌仍显示费用文本，而普通卡牌按钮在有 TriggerVisual 时隐藏费用。此 tag 作为"例外标记"覆盖隐藏逻辑。

dbf 5 条 CARD_TAG 记录（均为值 1，布尔语义）。写入方推测在服务端（静态标记），客户端只读。

## 代码引用

### Actor.cs — UpdateCostTextMesh，费用隐藏判断（行: 2746-2758）

```csharp
		private void UpdateCostTextMesh(EntityDef entityDef)
		{
			if (this.m_costTextMesh == null)
			{
				return;
			}
			if (this.HasHideStats(entityDef) || entityDef.HasTag(GAME_TAG.HIDE_COST) || (entityDef.IsCardButton() && entityDef.HasTriggerVisual() && (!GameMgr.Get().IsBattlegrounds() || !entityDef.HasTag(GAME_TAG.HAS_ACTIVATE_POWER))) || this.m_showCostOverride == -1 || (this.m_showCostOverride != 1 && ((entityDef.IsBaconSpell() && this.m_entity != null && this.m_entity.GetControllerSide() == Player.Side.FRIENDLY) || (!entityDef.IsBaconSpell() && this.UseTechLevelManaGem(false)))))
			{
				this.m_costTextMesh.Text = "";
				return;
			}
			this.m_costTextMesh.Text = Convert.ToString(entityDef.GetTag(GAME_TAG.COST));
		}
```

核心条件：`IsCardButton && HasTriggerVisual && (!IsBattlegrounds || !HasTag(HAS_ACTIVATE_POWER))`——在酒馆战棋中，有 HAS_ACTIVATE_POWER 的按钮不隐藏费用。

### Actor.cs — UpdateCostTextMesh，费用颜色更新（行: 3621-3622）

```csharp
			bool flag = this.m_entity.IsCardButton() && this.m_entity.HasTriggerVisual() && (!GameMgr.Get().IsBattlegrounds() || !this.m_entity.HasTag(GAME_TAG.HAS_ACTIVATE_POWER));
			int num = entity.GetCost();
```

同一布尔条件重复用于后续酒馆战棋费用覆盖逻辑（BACON_OVERRIDE_BG_COST 等）。

### GAME_TAG.cs — 枚举定义（行: 503）

```csharp
		HAS_ACTIVATE_POWER = 2840,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 5 | 5 张卡牌，值均为 1（布尔语义），isReferenceTag: 0 |

5 条 CARD_TAG 记录，全量来自 CARD_TAG。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_COST | 684 | UpdateCostTextMesh 中并列的费用隐藏条件 |
| BACON_OVERRIDE_BG_COST | 2437 | 同一方法中后续使用 flag 变量的酒馆战棋费用覆盖逻辑 |

## 值语义

**类型**：布尔（从 `HasTag` 存在性判断推断）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 无 Activate 技能——可能在特定条件下隐藏费用 |
| 1 或存在此 tag | 有 Activate 技能——在酒馆战棋中覆盖隐藏逻辑，保持费用显示 |

写入方推测在服务端（dbf 静态标记），客户端只读。
