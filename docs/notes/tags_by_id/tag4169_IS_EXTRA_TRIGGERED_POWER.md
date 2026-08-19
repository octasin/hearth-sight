# IS_EXTRA_TRIGGERED_POWER (4169)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 标记一个触发型异能（triggered power）是否为"额外触发"——即由其他效果触发而非原始条件直接触发的异能。在 `TriggerSpellController.CanPlayTriggerSpell()` 方法中，当实体的 `IS_EXTRA_TRIGGERED_POWER > 0` 且 `DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER > 0` 时，客户端抑制该触发的视觉特效（VFX）播放。

这一机制防止额外触发的异能播放重复或过量的视觉特效。当作为额外触发时，默认仍允许播放（仅 `IS_EXTRA_TRIGGERED_POWER > 0` 不阻止），只有同时设置了 `DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER` 才阻止。这提供了两层控制：服务端可以先标记"这是额外触发"，再选择性指定"这条额外触发不要播放特效"。

写入方（设置这两个 tag）未在客户端代码中。推测由服务端在构建触发任务列表时设置。

## 代码引用

### TriggerSpellController.cs — `CanPlayTriggerSpell()`（行：297）

```csharp
private bool CanPlayTriggerSpell(PowerTaskList taskList, global::Entity entity)
{
	Network.HistBlockStart blockStart = taskList.GetBlockStart();
	if (entity != null && blockStart != null && blockStart.TriggerKeyword == 2129)
	{
		int tag = entity.GetTag(GAME_TAG.SCORE_VALUE_1);
		if (entity.GetTag(GAME_TAG.SCORE_VALUE_2) + 1 < tag)
		{
			return false;
		}
	}
	return (entity == null || entity.GetTag(GAME_TAG.IS_EXTRA_TRIGGERED_POWER) <= 0 || entity.GetTag(GAME_TAG.DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER) <= 0) && !SpellUtils.IsNonMetaTaskListInMetaBlock(taskList);
}
```

触发法术播放的条件判断。`IS_EXTRA_TRIGGERED_POWER <= 0` 和 `DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER <= 0` 是逻辑或的关系——只要任一条件为真（≤0），就允许播放；两者都 > 0 时才阻止 VFX 播放。`IsNonMetaTaskListInMetaBlock` 是另一个独立的阻止条件。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER | 4174 | 在同一条件中与 `IS_EXTRA_TRIGGERED_POWER` 组合使用——两者都 > 0 时阻止 VFX |

## 值语义

**类型**：数值（布尔，0/1）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非额外触发——正常播放 VFX |
| > 0 | 这是额外触发的异能（仅标记，不影响 VFX——还需要 `DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER > 0` 才阻止） |

值语义基于代码中 `<= 0` 的判断逻辑推断。值的设置方未在客户端代码中。

## dbf

无 dbf 记录——纯运行时 tag，由服务端在构建触发时动态设置。
