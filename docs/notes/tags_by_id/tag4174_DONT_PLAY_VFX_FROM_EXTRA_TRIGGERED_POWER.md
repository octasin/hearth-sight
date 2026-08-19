# DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER (4174)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call site
> `_query_dbf_tag.py` → 12 records (CARD_TAG.json) | `_query_card_tag.py` → 12 cards
> 🔵 客户端可验证

## 机制

此 tag 与 IS_EXTRA_TRIGGERED_POWER (4169) 配合使用，控制额外触发的异能是否播放视觉特效。在 `TriggerSpellController.CanPlayTriggerSpell()` 中，同时检查两个 tag：只有当 `IS_EXTRA_TRIGGERED_POWER > 0` 且 `DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER > 0` 时，才抑制触发的 VFX 播放。

两层控制的逻辑：
1. 服务端先通过 `IS_EXTRA_TRIGGERED_POWER` 标记某次触发是"额外触发"
2. 再通过 `DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER` 选择性指定"这条额外触发不要播放特效"

条件为逻辑或的否定形式：`IS <= 0 || DONT_PLAY <= 0` 为真时允许播放。两个都 > 0 时才阻止。

写入方未在客户端代码中。推测由 dbf 静态配置——dbf 中有 12 张卡设置了此 tag，均为值 1，表明这些卡的额外触发异能需要抑制 VFX。

## 代码引用

### TriggerSpellController.cs — `CanPlayTriggerSpell()`（行：297）

```csharp
return (entity == null || entity.GetTag(GAME_TAG.IS_EXTRA_TRIGGERED_POWER) <= 0 || entity.GetTag(GAME_TAG.DONT_PLAY_VFX_FROM_EXTRA_TRIGGERED_POWER) <= 0) && !SpellUtils.IsNonMetaTaskListInMetaBlock(taskList);
```

与 `IS_EXTRA_TRIGGERED_POWER` 共享同一条件判断行。两者形成两级开关：两 tag 均 > 0 时阻止触发法术的 VFX 播放。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IS_EXTRA_TRIGGERED_POWER | 4169 | 前置条件——只有同时设置了 `IS_EXTRA_TRIGGERED_POWER`，此 tag 的值才影响 VFX 播放 |

## 值语义

**类型**：布尔（0/1）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 不抑制 VFX——额外触发的异能正常播放特效 |
| 1 | 抑制 VFX——额外触发的异能不播放特效（但需要 `IS_EXTRA_TRIGGERED_POWER > 0` 为前提） |

dbf 中 12 张卡的值均为 1，不存在值为 0 的记录（0 值无需显式配置）。

## dbf

CARD_TAG.json 中 12 条记录，12 张不同卡牌，值均为 1。这些卡拥有会产生额外触发的异能（如多次触发类效果），需要抑制额外触发时的重复 VFX。
