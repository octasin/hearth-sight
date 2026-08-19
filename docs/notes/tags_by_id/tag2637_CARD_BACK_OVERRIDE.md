# CARD_BACK_OVERRIDE (2637)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag, HasTag 存在）

## 机制

CARD_BACK_OVERRIDE 覆盖玩家的卡背显示。当 player entity 上有此 tag 时，客户端的卡背 ID 被强制设置为 tag 的值，而非使用玩家默认的卡背。

客户端在三个场景中使用此 tag：

1. **Player 初始化**：`Player.OnTagsUpdated()` 中检查 `HasTag(CARD_BACK_OVERRIDE)`，若有则调用 `SetOverrideCardBackId(GetTag(CARD_BACK_OVERRIDE))` 覆盖卡背——这是 tag 的核心消费，发生在 player 实体 tag 数据首次到达时
2. **Player tag 变更路由**：在 `Player.OnTagChanged()` 的大 switch 中，`CARD_BACK_OVERRIDE` 被显式列为需要触发 `IL_608` 分支处理的 tag（tag 变更时强制刷新卡背显示）
3. **Player tag 变更 switch 中的范围判断**：另一处 tag 变更路由中 `tag <= GAME_TAG.CARD_BACK_OVERRIDE` 作为 switch 分支边界

tag 的值是一个卡背 ID（整数引用）。dbf 无记录（纯运行时 tag），推测由服务端在特定场景（如借用对手卡背、特殊模式）动态设置。客户端只读。

## 代码引用

### Player.cs — OnTagsUpdated 初始覆盖（行: 60-63）

```csharp
if (base.HasTag(GAME_TAG.CARD_BACK_OVERRIDE))
{
    this.SetOverrideCardBackId(base.GetTag(GAME_TAG.CARD_BACK_OVERRIDE));
}
```

Player 初始化时检查此 tag，将值作为卡背 ID 设置覆盖。这是核心消费代码。

### Player.cs — OnTagChanged 路由1（行: 1262）

```csharp
else if (tag <= GAME_TAG.CARD_BACK_OVERRIDE)
{
    if (tag <= GAME_TAG.WHIZBANG_DECK_ID)
    {
        // ...
    }
}
```

tag 变更路由 switch 中以此 tag 作为分支边界。

### Player.cs — OnTagChanged 路由2（行: 1335）

```csharp
if (tag != GAME_TAG.CARD_BACK_OVERRIDE)
{
    return;
}
goto IL_608;
// IL_608: 强制刷新卡背显示
```

tag 变更为此 tag 时，跳转到 IL_608 标签强制刷新卡背显示。

### GAME_TAG.cs — 枚举定义（行: 161）

```csharp
CARD_BACK_OVERRIDE = 2637,
CORPSES_SPENT_THIS_GAME = 2639,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。推测由服务端动态设置。

## 关联 tag

无明确关联 tag——此 tag 独立控制卡背覆盖，在 Player.cs 的 tag 变更路由中与 WHIZBANG_DECK_ID、PROGRESSBAR_SHOW 等不相干的 tag 共享 switch 结构，但无直接功能耦合。

## 值语义

- 类型：整数引用（卡背 ID）
- 值 = N (N > 0)：强制使用 ID 为 N 的卡背
- 值 = 0 或无此 tag：使用玩家默认卡背
- 写入方推测在服务端（特殊模式/对局中动态设置），客户端只读
