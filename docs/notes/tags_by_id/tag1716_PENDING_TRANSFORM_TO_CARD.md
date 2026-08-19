# PENDING_TRANSFORM_TO_CARD (1716)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag, HasTag）

## 机制

此 tag 标记一个实体"正在变形为另一张卡牌"。其值为目标卡牌的 **Card DB ID**。在变形动画完成前，客户端需要提前知道目标卡牌的身份以正确渲染 Actor 和设置 Quest/Questline 感叹号标记。

两处消费：

- **Actor 名称标记**（`Actor.cs`）：在卡牌背面文字设置中，如果实体有此 tag，读取目标卡牌的 DB ID，获取其完整定义（`GetFullDef`），检查目标卡牌是否为 Quest/SideQuest/Questline 类型——如果是，设置感叹号标记 "!"。这确保在变形过程中，Quest 卡牌的背面标记能正确显示为目标类型而非当前类型。
- **Zone Actor 选择**（`ActorNames.GetZoneActor`）：在获取区域 Actor 名称时，如果实体有此 tag，则用目标卡牌的 EntityDef 来决定使用哪个 Actor 模板，而非当前实体的 EntityDef。这意味着变形中的卡牌在视觉上会提前按目标卡牌的类型渲染（如用随从 Actor 替代法术 Actor）。

值的来源：dbf 无记录——纯运行时 tag。推测由服务端在触发变形效果时设置，值为目标卡牌的 Card DB ID。index 无 SetTag 引用，客户端只读。

## 代码引用

### Actor.cs — Quest 标记判断（行：4094-4104）

```csharp
if (this.m_entity.HasTag(GAME_TAG.PENDING_TRANSFORM_TO_CARD))
{
    int tag = this.m_entity.GetTag(GAME_TAG.PENDING_TRANSFORM_TO_CARD);
    using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(tag))
    {
        if (fullDef.EntityDef != null)
        {
            if (fullDef.EntityDef.IsQuest() || fullDef.EntityDef.IsSideQuest() || fullDef.EntityDef.IsQuestline())
            {
                text = "!";
```

HasTag 检查后 GetTag 读取目标 Card DB ID，加载目标卡牌的完整定义，检查是否为 Quest 系列——如果是，设置感叹号标记。

### ActorNames.cs — Zone Actor 选择（行：254-261）

```csharp
if (entity.HasTag(GAME_TAG.PENDING_TRANSFORM_TO_CARD))
{
    int tag = entity.GetTag(GAME_TAG.PENDING_TRANSFORM_TO_CARD);
    using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(tag))
    {
        if (fullDef.EntityDef != null)
        {
            return ActorNames.GetZoneActor(fullDef.EntityDef, zoneTag);
        }
    }
```

在获取区域 Actor 名称时，如果有此 tag，用目标卡牌的 EntityDef 来决定 Actor 模板，而非当前实体的 EntityDef。这意味着变形中的卡牌按目标卡牌的类型渲染。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| 无明确关联 tag | — | 此 tag 在 Actor 和 ActorNames 中独立判断，加载目标 DB ID 的完整定义即可获取所有相关信息 |

## 值语义

**类型**：引用（Card DB ID）

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 无待处理的变形 |
| > 0 | 值为变形目标卡牌的 Card DB ID |

dbf 无记录。此 tag 为纯运行时标记。
