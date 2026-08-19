# TITAN (2772)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 7 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 49 records (CARD_TAG 47 + KEYWORD_TEXT 1 + SUBSET_RULE 1) | `_query_card_tag.py` → 47 cards

## 机制

TITAN 是炉石传说中"泰坦"关键词的 tag。泰坦随从拥有三个特殊技能（泰坦能力），每回合可以使用其中一个，用过的能力在后续回合中不可再用。

客户端代码展示了 TITAN tag 的三种消费模式：
1. **实体属性查询**（`IsTitan()`）：判断实体是否为泰坦随从，供 UI 和游戏逻辑调用。
2. **Tag 变更响应**（`SetRealTimeIsTitan()`）：当 TITAN tag 值变化时触发，更新实体的实时泰坦状态。
3. **Tooltip 面板渲染**（`SetupKeywordPanelIfNecessary()`）：在卡牌 tooltip 中显示"泰坦"关键词面板，并在 GAMEPLAY 模式下检查父实体的 TITAN 状态以判断子卡牌（能力卡牌）是否"确实不可用"。

写入方未在客户端代码中——TITAN tag 由 dbf 静态数据在卡牌载入时设定，值恒为 1。泰坦能力的可用/已用状态由 `TITAN_ABILITY_USED_1/2/3`（3140/3141/3142）系列 tag 追踪，而非 TITAN tag 本身。

### 值的来源

dbf 静态表（CARD_TAG）。47 张泰坦卡牌在 CARD_TAG 中预设值为 1。对局中不变化——泰坦能力的使用状态由独立的 `TITAN_ABILITY_USED_*` tag 追踪。

### 生命周期

卡牌载入时由 dbf 设定，对局中不变。客户端在 tag 变更通知到达时调用 `SetRealTimeIsTitan()` 更新内部状态。

## 代码引用

### EntityBase.cs — `IsTitan()`（行：412）
```csharp
// Token: 0x0601306E RID: 77934 RVA: 0x0011B0FA File Offset: 0x001192FA
public bool IsTitan()
{
	return this.GetTag(GAME_TAG.TITAN) != 0;
}
```

实体属性查询方法——供其他系统判断实体是否为泰坦。`GetTag` 方式读取，非零即为泰坦。

### Entity.cs — Tag 变更处理（行：396）
```csharp
if (tag == GAME_TAG.TITAN)
{
	this.SetRealTimeIsTitan(change.Value);
	return;
}
```

在实体的 tag 变更处理管线中，当变更的 tag 是 TITAN 时，调用 `SetRealTimeIsTitan()` 更新实时状态。这是 tag 变更通知的消费者。

### Entity.cs — Tag 遍历处理（行：2951）
```csharp
if (name != GAME_TAG.TITAN)
{
	continue;
}
this.SetRealTimeIsTitan(tag.Value);
continue;
```

在另一个 tag 遍历处理分支中（`TITAN` 作为 `<=` 比较的边界之一），对 TITAN tag 执行同样的 `SetRealTimeIsTitan()` 操作。这是同一功能的另一条代码路径。

### TooltipPanelManager.cs — 父实体泰坦状态检查（行：1059）
```csharp
bool flag = entity.HasTag(GAME_TAG.LITERALLY_UNPLAYABLE);
Entity parentEntity = entity.GetParentEntity();
bool flag2 = false;
if (parentEntity != null)
{
	flag2 = parentEntity.HasTag(GAME_TAG.TITAN);
}
return flag && flag2;
```

在 tooltip 面板管理器中，判断一张子卡牌（如泰坦能力卡牌）是否同时满足"确实不可用"（LITERALLY_UNPLAYABLE）且"父实体为泰坦"。这个组合判断用于区分"泰坦能力已用完导致不可用"与其他类型的不可用状态。

### TooltipPanelManager.cs — 关键词面板渲染（行：1438）
```csharp
bool flag = this.SetupKeywordPanelIfNecessary(entityInfo, tag);
if (flag && tag == GAME_TAG.TITAN && entityInfo.MainEntityBase.IsTitan() && SceneMgr.Get().GetMode() == SceneMgr.Mode.GAMEPLAY)
{
	break;
}
```

在 keyword 面板渲染循环中，当成功渲染 TITAN 关键词面板且当前实体确实是泰坦且在 GAMEPLAY 模式下时，跳出循环。这控制了泰坦关键词在 tooltip 中的显示逻辑。

### TooltipPanelManager.cs — GAMEPLAY 特殊处理（行：1668）
```csharp
if (num != 0 && tag == GAME_TAG.TITAN)
{
	if (mode == SceneMgr.Mode.GAMEPLAY)
	{
		int entityId = entityBase.GetEntityId();
		Entity entity = GameState.Get().GetEntity(entityId);
		// ... further TITAN-specific UI handling
	}
}
```

在另一个 keyword 渲染路径中，对 TITAN tag 进行 GAMEPLAY 模式下的特殊处理（获取实体、卡牌信息等），用于生成更详细的泰坦 tooltip。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TITAN_ABILITY_USED_1 | 3140 | 追踪泰坦的第一个能力是否已使用——三态之一，泰坦每回合可选一个未使用的泰坦能力 |
| TITAN_ABILITY_USED_2 | 3141 | 追踪泰坦的第二个能力是否已使用 |
| TITAN_ABILITY_USED_3 | 3142 | 追踪泰坦的第三个能力是否已使用 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非泰坦 |
| 1 | 泰坦随从——拥有三个可选泰坦能力 |
