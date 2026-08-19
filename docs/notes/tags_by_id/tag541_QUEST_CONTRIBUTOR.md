# QUEST_CONTRIBUTOR (541)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

QUEST_CONTRIBUTOR 有两个独立用途：

1. **值作为引用**：tag 值为一个卡牌 DBF ID，指向贡献了任务进度的实体。QuestProgressUI 在 `UpdateQuestDetailText()` 中读取此值，通过 `DefLoader.Get().GetEntityDef(tag)` 查找 EntityDef 获取卡牌名称，用于任务 UI 的标题显示。

2. **存在性检查**：QuestProgressUI 和 QuestlineProgressUI 在 Update() 中遍历手牌，对带有此 tag 的卡牌调用 `LayerUtils.SetLayer(card, IgnoreFullScreenEffects)`——使这些"贡献者"卡牌在全屏任务进度动画中不被遮挡，保持可见。

此 tag 的写入方未在客户端代码中。推测由服务端在任务进度更新时将贡献了进度的卡牌实体标记此 tag。dbf 无记录——此 tag 不在卡牌模板中预设，是运行时动态赋值。

### 值的来源

运行时由服务端动态设置——值是指向贡献实体的 DBF ID。dbf 中无 CARD_TAG 记录。

### 生命周期

在任务 UI 展示期间读取。对局中 tag 值在一次设置后推测不变化，但服务端是否在中途修改不可确认（写入方未在客户端代码中）。

## 代码引用

### QuestProgressUI.cs — `UpdateQuestDetailText()`（行：80-88）

```csharp
private void UpdateQuestDetailText()
{
    Entity entity = this.m_originalQuestActor.GetEntity();
    bool active = false;
    if (entity.HasTag(GAME_TAG.QUEST_CONTRIBUTOR))
    {
        int tag = entity.GetTag(GAME_TAG.QUEST_CONTRIBUTOR);
        EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
        if (entityDef != null)
        {
            this.m_QuestDetailText.Text = entityDef.GetName();
            active = true;
        }
    }
}
```

**消费方式**：HasTag 检查是否存在 + GetTag 读取值作为 DBF ID 查找卡牌名称。这是 tag 值作为"引用"的明确证据。

### QuestProgressUI.cs — 手牌渲染层设置（行：169-175）

```csharp
foreach (Card card in GameState.Get().GetFriendlySidePlayer().GetHandZone().GetCards())
{
    if (card.GetEntity().HasTag(GAME_TAG.QUEST_CONTRIBUTOR))
    {
        LayerUtils.SetLayer(card.gameObject, GameLayer.IgnoreFullScreenEffects);
    }
}
```

**消费方式**：HasTag 存在性检查——不关心值是多少，只关心"是否有此 tag"。带有此 tag 的卡牌被设为 IgnoreFullScreenEffects 渲染层，在全屏特效中保持可见。

### QuestlineProgressUI.cs — 任务线手牌渲染层（行：147-153）

```csharp
foreach (Card card in GameState.Get().GetFriendlySidePlayer().GetHandZone().GetCards())
{
    if (card.GetEntity().HasTag(GAME_TAG.QUEST_CONTRIBUTOR))
    {
        LayerUtils.SetLayer(card.gameObject, GameLayer.IgnoreFullScreenEffects);
    }
}
```

**消费方式**：与 QuestProgressUI 完全相同的模式。QuestProgressUI 处理普通任务的展示，QuestlineProgressUI 处理任务线的展示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUEST_PROGRESS | 534 | 同一 UI 系统中读取，任务进度计数 |
| QUEST_PROGRESS_TOTAL | 535 | 同一 UI 系统中读取，任务进度总量 |

## 值语义

**类型**：引用（卡牌 DBF ID）

| 值 | 含义 |
|----|------|
| N > 0 | 贡献实体的 DBF 卡牌 ID，通过 `DefLoader.Get().GetEntityDef(tag)` 解析为卡牌名称 |

值通过 `DefLoader.Get().GetEntityDef(tag)` 查找 EntityDef——明确将 tag 值作为卡牌 ID 使用。写入方未在客户端代码中。

dbf 无记录——纯运行时 tag。
