# LETTUCE_KEEP_LAST_STANDING_MINION_ACTOR (1976)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

LETTUCE_KEEP_LAST_STANDING_MINION_ACTOR 是佣兵战纪（Mercenaries）模式中使用的 tag，设置在 GameEntity 上，控制是否**保留最后存活佣兵的显示 actor**。

此 tag 作为 `PreventLastStandingMinionFromLeavingPlay()` 方法的前置条件。当此 tag 存在时，系统会阻止最后存活的佣兵单位离开战场——即使服务端发送了离场变更，客户端仍保留其视觉表现。

### 值的来源

值设置在 GameEntity 上，由服务端/规则决定。写入方未在客户端代码中暴露。

### 生命周期

推测：此 tag 在特定佣兵任务/关卡的游戏开始时被设置，整个对局期间保持不变。

## 代码引用

### ZoneMgr.cs — `PreventLastStandingMinionFromLeavingPlay()`（行：2066）

```csharp
if (!GameState.Get().GetGameEntity()
    .HasTag(GAME_TAG.LETTUCE_KEEP_LAST_STANDING_MINION_ACTOR))
{
    return false;
}
if (serverChangeList == null)
{
    // ... error handling ...
    return false;
}
HashSet<int> lastStandingMinions = this.GetLastStandingMinions(serverChangeList);
if (lastStandingMinions == null || lastStandingMinions.Count == 0)
{
    // ...
```

此方法是 ZoneMgr（区域管理器）中的一个保护性方法。首先检查 GameEntity 的此 tag——如果 tag 不存在，方法立即返回 false（不阻止离场），即默认行为允许最后存活的佣兵正常离场。如果 tag 存在，则进一步检查服务端变更列表，找到最后存活的佣兵并阻止其离场。

## 关联 tag

无明确关联 tag。此 tag 仅在佣兵战纪的 ZoneMgr 中使用，与其他 tag 无直接交互。

## 值语义

**类型**：布尔标记

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 不保留最后存活佣兵——正常处理离场 |
| 1 | 保留最后存活佣兵的 actor——阻止其离场 |

**dbf**：无 dbf 记录——纯运行时 tag，由游戏规则在特定任务中设置。
