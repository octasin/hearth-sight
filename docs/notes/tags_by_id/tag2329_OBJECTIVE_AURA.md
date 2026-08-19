# OBJECTIVE_AURA (2329)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 14 条记录 (CARD_TAG.json 14) | `_query_card_tag.py` → 14 cards
> 🔵 客户端可验证

## 机制

OBJECTIVE_AURA 是"目标光环"视觉标记。拥有此 tag 的英雄/随从在场上使用特殊的光环式 actor 预制体（`Card_Play_Hero_Trigger_Aura.prefab`），而不是普通的英雄触发器预制体（`Card_Play_Hero_Trigger.prefab`）。

客户端唯一消费代码在 ActorNames.cs 的 `GetPlayActorByTags()` 方法中——在判断实体是否使用"触发器"型 actor 后（`flag6`），进一步检查 OBJECTIVE_AURA tag，如果存在则返回带光环特效的预制体。此模式与 passive buff（被动光环）或 Sigil（符文）的视觉区分类似——都是通过 tag 选择不同的视觉呈现。

14 条 CARD_TAG 记录全部值为 1、isReferenceTag=0，说明此 tag 通过 dbf 直接配置在卡牌上。

## 代码引用

### ActorNames.cs — 光环 actor 预制体选择（行：202-208）
```csharp
if (flag6)
{
	if (entityBase.HasTag(GAME_TAG.OBJECTIVE_AURA))
	{
		return "Card_Play_Hero_Trigger_Aura.prefab:cf92394f0897f4443a5593d3b30be4af";
	}
	return "Card_Play_Hero_Trigger.prefab:61b3b672a79aecf46a40b7d88e2e1637";
}
```
`flag6` 为 true 表示实体应使用"触发器"型 actor（通常用于场上持续效果类卡牌）。在此分支内，HasTag(OBJECTIVE_AURA) 检查决定使用哪个预制体：有 tag→光环版（`Hero_Trigger_Aura`），无 tag→普通版（`Hero_Trigger`）。上下文还包括 Sigil（符文）和 DemonHunter 职业的特定 actor 选择逻辑。

## 关联 tag

无明确关联 tag（代码引用仅此一处，上下文中的 Sigil 和 DemonHunter 分支通过 CLASS tag 区分，非 tag 级别关联）。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无光环——使用普通触发器 actor 预制体（默认） |
| 1 | 有光环——使用 `Card_Play_Hero_Trigger_Aura` 预制体，所有 14 条 CARD_TAG 记录均为 1 |

## dbf 数据

CARD_TAG 中 14 条记录，值全为 1，全部 isReferenceTag=0（直接配置）。无 KEYWORD_TEXT 等其他 dbf 记录——此 tag 仅影响视觉呈现，无对应的关键词工具提示。
