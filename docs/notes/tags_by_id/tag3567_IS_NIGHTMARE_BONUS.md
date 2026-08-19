# IS_NIGHTMARE_BONUS (3567)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 23 records (CARD_TAG.json) | `_query_card_tag.py` → 23 cards
> 🔵 客户端可验证（GetTag + HasTag 存在）

## 机制

此 tag 标记一张卡牌为"梦魇奖励"（Nightmare Bonus / Dark Gift）附魔。在炉石传说中，梦魇奖励是一种特殊的附魔（Enchantment）机制，某些卡牌（如术士的梦魇相关卡牌）会为随从附加额外的奖励效果。这些奖励附魔在 UI 上需要特殊处理。

客户端通过此 tag 在多个层面识别梦魇奖励：

- **Actor 描述文本切换**：在 `Actor` 中，当实体携带此 tag 时，客户端使用酒馆战棋任务专用的描述文字组件（`baconQuestDescriptionMesh`）来渲染描述文本，而非默认的描述组件。同时也适用于酒馆战棋任务实体的描述渲染
- **Card Actor 初始化**：在 `Card` 的 Actor 创建逻辑中，当实体为酒馆战棋任务或携带此 tag 时，使用 `UseBattlegroundQuestComponent()` 替换默认组件，将卡牌转换为战棋任务风格的视觉展示
- **Tooltip 展示**：`TooltipPanelManager` 在构建"暗黑赠礼"（Dark Gift）tooltip 时，通过遍历附魔列表检查此 tag 值是否为 1，来收集梦魇奖励附魔并展示在 tooltip 中

### 值的来源

dbf 静态配置（`CARD_TAG` 表，23 条记录，全部值为 1）。写入方为数据配置。

### 生命周期

对局中不变。此 tag 在附魔实体创建时从 dbf 加载，整个对局期间只读。

## 代码引用

### Actor.cs — 描述文本组件切换（行：4716）
```csharp
bool flag4 = (GameMgr.Get() != null && GameMgr.Get().IsBattlegrounds() && (flag2 || flag3)) || (this.m_entity != null && this.m_entity.HasTag(GAME_TAG.IS_NIGHTMARE_BONUS));
if (this.m_descriptionMesh != null)
{
	this.m_descriptionMesh.SetActive(!flag4);
}
if (this.m_baconQuestDescriptionMesh != null)
{
	this.m_baconQuestDescriptionMesh.SetActive(flag4);
}
```

描述文本组件的激活逻辑（行 4716）：旗标 `flag4` 在两种情况下为真——(1) 酒馆战棋模式 + 实体为任务；(2) 实体携带此 tag。满足条件时，隐藏默认描述组件，激活酒馆战棋任务专用的 `baconQuestDescriptionMesh`。

### Card.cs — Actor 初始化选择（行：6565）
```csharp
if ((GameMgr.Get().IsBattlegrounds() && this.m_entity.IsQuest()) || this.m_entity.HasTag(GAME_TAG.IS_NIGHTMARE_BONUS))
{
	this.UseBattlegroundQuestComponent();
	this.UpdateRewardActor();
}
```

Card Actor 创建逻辑（行 6565）：与 Actor.cs 相同的双重条件——战棋任务或梦魇奖励。满足条件时调用 `UseBattlegroundQuestComponent()` 替换为战棋任务组件，再调用 `UpdateRewardActor()` 更新奖励视觉。

### TooltipPanelManager.cs — 暗黑赠礼 tooltip 收集（行：1744）
```csharp
foreach (Entity entity6 in displayedEnchantments)
{
	if (entity6.GetTag(GAME_TAG.IS_NIGHTMARE_BONUS) == 1)
	{
		list.Add(entity6);
	}
}
if (list.Count == 0)
{
	Log.Gameplay.PrintWarning("{0} claims to have dark gifts but doesn't have any dark gift enchantments attatched", ...);
	return false;
}
```

暗黑赠礼 tooltip 构建（行 1744）：遍历实体的附魔列表，筛选 `GetTag(IS_NIGHTMARE_BONUS) == 1` 的附魔。若未找到任何梦魇奖励附魔，输出警告日志并返回 false。

## 关联 tag

无在相关代码块中直接关联的其他 GAME_TAG。此 tag 的消费模式独立——主要与 BG 任务系统（`IsQuest()` / `UseBattlegroundQuestComponent()`）平行使用，共享相同的 UI 组件但通过路径条件组合而非 tag 引用关联。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 此附魔为梦魇奖励/Dark Gift——使用战棋任务风格的视觉组件展示 |
| 0 或未设置 | 普通附魔，使用默认视觉组件 |

dbf 中 23 条记录全部为值 1。
