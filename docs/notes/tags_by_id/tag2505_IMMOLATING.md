# IMMOLATING (2505)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 3 records (CARD_TAG.json) | `_query_card_tag.py` → 3 cards
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

IMMOLATING 标记一个随从是否正在经历"献祭"（immolate）状态——一种分阶段播放视觉特效的动画状态机。

客户端在 `Actor.Action` 的 tag 变更处理中，通过 `HasTag(GAME_TAG.IMMOLATING)` 判断实体是否处于献祭状态。若实体无此 tag，发送 `"Idle"` 动画事件；若有此 tag，则进一步检查 `IMMOLATESTAGE`（2600）的值以确定播放哪个阶段的动画（Stage02 / Stage03 / Birth）。

此 tag 还与 `SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT`（4213）协同工作——如果对手方实体有该抑制 tag，则跳过整个献祭动画逻辑。

此 tag 的值来自 dbf 静态配置（3 张卡牌，全部值为 1）。客户端仅检查 tag 是否存在（`HasTag`），不检查具体数值——只要 tag 存在且值非 0，就进入献祭视觉逻辑。写入方推测在服务端，由 power 脚本在献祭触发时设置。

## 代码引用

### Actor.cs — OnTagChanged 中的献祭视觉处理（行: 5630-5680）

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

这段代码是献祭视觉特效的完整状态机。IMMOLATING 作为门控 tag——无此 tag 时直接进入 Idle 状态；有此 tag 时由 IMMOLATESTAGE 的值决定动画阶段。

### GAME_TAG.cs — 枚举定义（行: 1951）

```csharp
ROOTED = 2179,
VULNERABLE,
IMMOLATING = 2505,
SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT = 4213,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 3 | 全部值为 1，isReferenceTag: 0 |

3 条记录全部值为 1（布尔语义——"有此 tag 即处于献祭状态"）。全量来自 CARD_TAG。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMOLATESTAGE | 2600 | 同一代码路径的核心驱动 tag——控制献祭动画在哪个阶段（1/2/3 → Stage03/Stage02/Birth） |
| SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT | 4213 | 同一代码路径的抑制 tag——对手方有此 tag 时跳过献祭视觉，保护隐藏信息 |

## 值语义

- 类型：布尔（从代码只检查 `HasTag` 判断存在性 + dbf 中所有值均为 1 推断）
- 值 = 1：实体处于献祭状态，激活动画状态机
- 值 = 0 或无此 tag：实体不在献祭状态，走 Idle 动画
- 写入方由服务端控制（推测 power 脚本在施放献祭法术时设置），客户端只读
