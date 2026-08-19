# IS_RELAUNCHED_STARSHIP (4030)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记一个星舰（Starship）是否为**重新发射**（relaunched）。此 tag 影响星舰发射动画的延迟时间：首次发射的星舰使用 2 秒的着陆延迟，而重新发射的星舰仅使用 0.5 秒——缩短的动画时间避免重复发射的冗长等待。

在 `PowerProcessor` 处理星舰发射触发任务时，检查触发源实体是否拥有此 tag，并据此设置 `delayAmount`。此 tag 不影响星舰的功能效果，仅影响客户端的动画时序。

值的来源：此 tag 在客户端代码中仅被读取（HasTag），且 dbf 中无记录。写入方未在客户端代码中，推测由服务端在星舰被重新发射时设置。

### 生命周期

对局中由服务端动态设置。星舰首次发射后，再次发射时服务端标记此 tag。对局中可变。

## 代码引用

### PowerProcessor.cs — 星舰发射任务列表处理（行：1706-1714）

```csharp
float delayAmount = 2f;
if (sourceEntity.HasTag(GAME_TAG.IS_RELAUNCHED_STARSHIP))
{
	delayAmount = 0.5f;
}
this.m_starshipLaunchTriggerTasks.Add(taskList);
if (actor != null)
{
	this.m_IsWaitingForStarshipLandingDelay = true;
	actor.StartCoroutine(this.DoTaskListAfterDelay(delayAmount));
	actor.HasUsedStarshipLaunchAnimationDelay = true;
}
```

核心逻辑：根据触发源实体是否拥有此 tag 决定着陆延迟。首次发射 = 2 秒，重新发射 = 0.5 秒。延迟后执行 `DoTaskListAfterDelay` 处理发射触发任务。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STARSHIP_LAUNCH_TRIGGER | 4013 | 关联——标记实体有星舰发射触发能力 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 星舰为重新发射，动画延迟 0.5 秒 |
| 不存在（HasTag = false） | 星舰首次发射，动画延迟 2 秒 |

值由服务端动态设置，dbf 无静态配置记录。
