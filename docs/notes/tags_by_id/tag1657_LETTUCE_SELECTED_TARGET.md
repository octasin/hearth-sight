# LETTUCE_SELECTED_TARGET (1657)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

存储佣兵战纪（Lettuce/Mercenaries）中佣兵当前选中目标的 entity ID。用于在显示技能面板时绘制目标箭头指示器。

`LettuceZoneController.cs` 在显示佣兵技能面板后，读取此 tag 的整数值作为 entity ID，通过 `GameState.Get().GetEntity()` 查找目标实体。如果目标实体存在，则创建静态目标箭头（`TargetReticleManager.CreateStaticTargetArrow`）从佣兵指向目标，并设置抛物线高度为 0.4（近乎直线的短箭头），视觉上标记当前选中目标。

### 值的来源

此 tag 无 dbf 记录。推测由客户端 UI 交互逻辑动态设置——当玩家在佣兵界面中选择目标时写入。写入方未在搜索范围内确认，但推测为客户端侧操作。

### 生命周期

推测在玩家选择目标时设置，目标变更时更新。对局中可能频繁变化。

## 代码引用

### LettuceZoneController.cs — 技能面板显示（行：87-97）

```csharp
if (x != null)
{
    int tag = entity.GetTag(GAME_TAG.LETTUCE_SELECTED_TARGET);
    Entity entity4 = this.m_gameState.GetEntity(tag);
    if (entity4 != null)
    {
        TargetReticleManager.Get().CreateStaticTargetArrow(entity, entity4);
        TargetReticleManager.Get().SetTargetArrowLinkLayer(GameLayer.Default);
        TargetReticleManager.Get().SetParabolaHeight(0.4f);
    }
}
```

读取 LETTUCE_SELECTED_TARGET 值作为 entity ID，在技能面板显示时绘制指向目标的箭头。

### GAME_TAG.cs — 枚举定义（行：2031）

```csharp
LETTUCE_SELECTED_TARGET = 1657,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_CONTROLLER | 1653 | 同属佣兵模式系列 |

## 值语义

**类型**：数值（entity ID 引用）

| 值 | 含义 |
|----|------|
| 正整数 | 当前选中目标的 entity ID |
| 0 / 未设置 | 无选中目标 |

dbf 无记录——推测为客户端 UI 运行时设置。
