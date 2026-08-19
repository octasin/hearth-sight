# INTERACTABLE_OBJECT_COST (4090)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

此 tag 存储可交互对象的法力消耗值。当玩家处于反向目标模式（Reverse Target Mode）且正在查看一张拥有替代费用（Alternate Cost）的卡牌时，客户端从当前选中的可交互对象上读取此 tag 值，用它覆盖卡牌费用文本的显示。

具体流程：`ActivateAlternateCostAction` 激活替代费用显示时，若配置了 `m_overrideCostTextWithInteractableObjectCost = true`，则从 `GameState.GetInteractableObject()` 获取当前交互对象的实体，读取其 `INTERACTABLE_OBJECT_COST` 值来更新费用文本的颜色和数字。

写入方未在客户端代码中，推测由 dbf 静态配置。

## 代码引用

### ActivateAlternateCostAction.cs — `OnEnter()`（行：51-54）

```csharp
if (this.m_overrideCostTextWithInteractableObjectCost.Value)
{
	if (GameState.Get() != null && GameState.Get().IsInReverseTargetMode() && GameState.Get().GetInteractableObject() != null)
	{
		int tag = GameState.Get().GetInteractableObject().GetEntity().GetTag(GAME_TAG.INTERACTABLE_OBJECT_COST);
		card.GetActor().UpdateTextColor(card.GetActor().m_costTextMesh, tag, tag, true);
		int tag2 = GameState.Get().GetInteractableObject().GetEntity().GetTag(GAME_TAG.INTERACTABLE_OBJECT_COST);
		card.GetActor().UpdateNumberText(card.GetActor().m_costTextMesh, Convert.ToString(tag2));
	}
}
else if (card.GetEntity() != null)
{
	card.GetActor().UpdateCostTextMesh(card.GetEntity());
}
```

在替代费用激活时（`m_overrideCostTextWithInteractableObjectCost` 开启），从当前交互对象获取 `INTERACTABLE_OBJECT_COST` 值，分别用于更新费用文本颜色（`UpdateTextColor`）和费用数字（`UpdateNumberText`）。tag 值读取了两次——分别用于颜色和数字显示。若未启用交互对象费用覆盖，则走正常的 `UpdateCostTextMesh` 路径显示卡牌自身费用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| INTERACTABLE_OBJECT | 4089 | 此 tag 所属的实体类型——`INTERACTABLE_OBJECT_COST` 从标记为 `INTERACTABLE_OBJECT` 的实体上读取 |

## 值语义

**类型**：数值（法力消耗）

| 值 | 含义 |
|----|------|
| 0 | 交互对象消耗为 0 费 |
| >0 | 交互对象的具体法力消耗值 |

当前版本仅观察到值 0。

## dbf

CARD_TAG.json 中 1 条记录：cardId 120968（"Underfel Rift"），值 = 0。该卡同时拥有 INTERACTABLE_OBJECT (4089) 且值为 1。两者共同配置了一个零费用的可交互对象（传送门）。
