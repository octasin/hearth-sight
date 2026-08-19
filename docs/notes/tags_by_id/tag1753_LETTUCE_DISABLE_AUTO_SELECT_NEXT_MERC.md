# LETTUCE_DISABLE_AUTO_SELECT_NEXT_MERC (1753)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

LETTUCE_DISABLE_AUTO_SELECT_NEXT_MERC 是一个布尔标记 tag，用于在佣兵（Lettuce/Mercenaries）模式中禁用"自动选择下一个待操作佣兵"的行为。

唯一消费点在 `LettuceMissionEntity.AutoSelectNextPendingMercenary()` 中：函数入口处检查此 tag——如果实体持有此 tag，整个自动选择逻辑被跳过，直接返回。

此 tag 挂载在 GameEntity（LettuceMissionEntity）上。写入方未在客户端代码中——tag 的值由服务端下发。推测用于特定的教程关卡或剧情场景中，需要阻止自动佣兵切换以引导玩家手动操作。

## 代码引用

### LettuceMissionEntity.cs — `AutoSelectNextPendingMercenary()`（行：343-348）

```csharp
private void AutoSelectNextPendingMercenary()
{
	if (base.HasTag(GAME_TAG.LETTUCE_DISABLE_AUTO_SELECT_NEXT_MERC))
	{
		return;
	}
	if (ZoneMgr.Get().GetLettuceAbilitiesSourceEntity() != null)
```

自动选择下一个待操作佣兵的入口函数——如果 LETTUCE_DISABLE_AUTO_SELECT_NEXT_MERC 被设置，直接返回跳过所有自动选择逻辑。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ACTION_STEP_TYPE | 1700 | 同系统——AutoSelectNextPendingMercenary 在 ACTION_STEP_TYPE == DEFAULT 时被调用 |

## 值语义

**类型**：布尔（开关标记）

| 值 | 含义 |
|----|------|
| 0 或未设置 | 允许自动选择下一个佣兵（默认行为） |
| 非零 | 禁用自动选择 |

dbf 无记录——纯运行时 tag，值由服务端下发。
