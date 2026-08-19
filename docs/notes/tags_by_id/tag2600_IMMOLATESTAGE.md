# IMMOLATESTAGE (2600)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 5 call sites
> `_query_dbf_tag.py` → 3 records (CARD_TAG.json) | `_query_card_tag.py` → 3 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

IMMOLATESTAGE 控制献祭（Immolate）动画的当前阶段。在 `IMMOLATING`（2505）标记实体处于献祭状态的前提下，此 tag 的值决定播放哪个动画：1 → Stage03、2 → Stage02、3 → Birth。

客户端在两个文件中读取此 tag：

1. **Actor.cs — OnTagChanged 动画驱动**：当 tag 变更为 IMMOLATESTAGE 时，根据新旧值的变化判断动画方向并发送 Unity 动画事件。有三层门控：先检查 `SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT`（4213）→ 检查 `IMMOLATING`（2505）→ 根据 IMMOLATESTAGE 值决定具体动画。详见 IMMOLATING 文档中的完整状态机代码。

2. **Entity.cs — tag 变更处理路由**：在实体的 tagChange 处理大 switch 中，IMMOLATESTAGE 作为一个需要触发 `OnTagChanged` 处理的 tag 被显式列出。这意味着此 tag 的值变化会触发实体的完整 tag 变更处理流程。

此 tag 的值来自 dbf 静态配置——3 张献祭相关卡牌（与 `IMMOLATING` 相同的 3 张卡牌：115635、115638、115640），全部配置为值 3。客户端仅读取，写入方推测在服务端（power 脚本在献祭进行中更新阶段值）。

## 代码引用

### Actor.cs — OnTagChanged 中的献祭阶段动画（行: 5630-5680）

```csharp
Entity entity = card.GetEntity();
if (entity != null)
{
    bool flag = entity.HasTag(GAME_TAG.SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT);
    if (card.GetControllerSide() == Player.Side.OPPOSING && flag)
    {
        return;
    }
}
if (tagChanged == GAME_TAG.SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT && newValue == 0)
{
    if (entity == null)
    {
        return;
    }
    int tag = entity.GetTag(GAME_TAG.IMMOLATESTAGE);
    if (tag == 3)
    {
        component.SendEvent("Birth");
        return;
    }
    if (tag == 2)
    {
        component.SendEvent("Stage02");
        return;
    }
    if (tag == 1)
    {
        component.SendEvent("Stage03");
        return;
    }
}
else
{
    if (!entity.HasTag(GAME_TAG.IMMOLATING))
    {
        component.SendEvent("Idle");
        return;
    }
    if (tagChanged == GAME_TAG.IMMOLATESTAGE && oldValue != 2 && newValue == 2)
    {
        component.SendEvent("Stage02");
        return;
    }
    if (tagChanged == GAME_TAG.IMMOLATESTAGE && oldValue != 1 && newValue == 1)
    {
        component.SendEvent("Stage03");
        return;
    }
}
```

此代码展示了 IMMOLATESTAGE 在动画状态机中的两个角色：
1. **直接驱动**（else 分支）：当 tagChanged 本身就是 IMMOLATESTAGE 时，根据新值的变化方向播放对应动画
2. **静态读取**（SUPPRESS 被移除时）：读取当前 IMMOLATESTAGE 的值，一次性播放对应动画（不关心旧值）

### Entity.cs — tag 变更路由（行: 1046）

```csharp
if (tag != GAME_TAG.IMMOLATESTAGE)
{
    if (tag - GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID > 3)
    {
        return;
    }
    // ... PlayerLeaderboardManager 处理
}
```

此代码块处于实体的 tag 变更处理大 switch 中。当 tag 变更涉及 IMMOLATESTAGE 时，跳过此 return 分支，使其进入后续的 OnTagChanged 处理流程。

### GAME_TAG.cs — 枚举定义（行: 1961）

```csharp
IMMOLATING = 2505,
SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT = 4213,
// ... 间隔 ...
IMMOLATESTAGE = 2600,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 3 | 全部值为 3，isReferenceTag: 0 |

3 条记录（cardId 115635、115638、115640），与 IMMOLATING 的卡牌完全一致，全部值为 3。全量来自 CARD_TAG。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMOLATING | 2505 | 前置门控 tag——IMMOLATING 存在时 IMMOLATESTAGE 才生效；无 IMMOLATING 时直接 Idle |
| SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT | 4213 | 最外层抑制 tag——对手方有此 tag 时跳过所有献祭动画，IMMOLATESTAGE 不被读取 |

## 值语义

- 类型：枚举（3 阶段动画标记）
- 值 = 1：Stage03 动画
- 值 = 2：Stage02 动画
- 值 = 3：Birth 动画（初始状态/满阶段）
- dbf 中 3 条记录值均为 3（Birth 状态），运行时由服务端更新到 2 或 1 以驱动动画推进
- 写入方推测在服务端（power 脚本在献祭进行中更新），客户端只读
