# TIMES_BEEN_TRANSFORMED (2321)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

TIMES_BEEN_TRANSFORMED 是一个数值 tag，记录实体被变形（transformed）的次数。在回合回溯（Rewind）机制中使用——`RewindGameSpellController` 在过滤需要回溯的 power task 时，将此 tag 加入优先级 tag 列表，确保变形相关状态被正确追踪和回退。

推测这是一个纯运行时计数器 tag，用于回溯/回退系统判定哪些实体状态需要被还原（从 RewindGameSpellController 的使用上下文推断）。dbf 无记录，客户端仅作为枚举值引用（添加到 tag 列表中），不读取具体值。写入方未在客户端代码中。

## 代码引用

### RewindGameSpellController.cs -- `FilterPowerTaskList()`（行：237-244）
```csharp
private void FilterPowerTaskList(Dictionary<int, PowerTask> powerTaskMap)
{
    Map<int, Entity> entityMap = GameState.Get().GetEntityMap();
    List<GAME_TAG> priorityTagsList = this.GetPriorityTagsList();
    List<GAME_TAG> list = new List<GAME_TAG>
    {
        GAME_TAG.TIMES_BEEN_TRANSFORMED
    };
```
在回退法术控制器中，TIMES_BEEN_TRANSFORMED 被加入一个额外的 tag 列表，用于在过滤 power task（网络同步的操作任务）时标记需要优先处理的 tag。回溯系统需要知道哪些实体被变形过，以便正确回退。

## 关联 tag

无明确关联 tag。此 tag 仅在 RewindGameSpellController 的回溯逻辑中使用，其关联 tag 取决于运行时回溯场景。

## 值语义

**类型**：数值（推测为整数计数器）

| 值 | 含义 |
|----|------|
| 0 | 未被变形过（默认） |
| >0 | 变形次数 |

推测基于：tag 名称中 "TIMES" 暗示计数器语义。具体值域和触发条件未在客户端代码中验证。
