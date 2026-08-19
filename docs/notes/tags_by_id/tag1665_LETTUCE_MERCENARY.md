# LETTUCE_MERCENARY (1665)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 5 call sites
> `_query_dbf_tag.py` → 866 records (CARD_TAG 864 + SUBSET_RULE 2) | `_query_card_tag.py` → 864 cards

## 机制

标记一张卡牌为佣兵战纪（Lettuce/Mercenaries）的佣兵单位。客户端有五处消费点，按用途分为三类：

1. **身份判定**：`Entity.cs` 的 `IsMercenary()` 方法（行 3715）和 `EntityBase.cs` 的 `IsLettuceMercenary()` 方法（行 398-400）都直接检查此 tag——前者返回布尔值（HasTag），后者返回 `GetTag > 0`。这两处为其他系统提供"是否为佣兵"的判断接口。

2. **Actor 更新判定**：`Entity.cs` 的 `ShouldUpdateActorOnChangeEntity()` 方法（行 113）在实体变更时检查此 tag 是否发生变化，若变化则触发 Actor 重建。这意味着佣兵身份的改变会导致视觉效果刷新。

3. **Tooltip 显示**：`TooltipPanelManager.cs` 在两处（行 68、行 202）检查实体是否为此 tag，值为佣兵时设置 `isMercenary = true`，影响提示框的布局和显示逻辑。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 864 条记录，全部值为 1（布尔标记）。SUBSET_RULE 中有 2 条记录，均检查 `m_minValue: 0, m_maxValue: 0`（即排除有此 tag 的卡牌）。写入方未在客户端代码中。

### 生命周期

卡牌初始化时由服务端设置，对局中不变——佣兵身份是静态属性。客户端仅读取。具体设置时机未在客户端代码中暴露。

## 代码引用

### Entity.cs — `IsMercenary()`（行：3713-3716）

```csharp
public bool IsMercenary()
{
    return base.HasTag(GAME_TAG.LETTUCE_MERCENARY);
}
```

简洁的布尔判断接口，供各处调用。

### EntityBase.cs — `IsLettuceMercenary()`（行：398-401）

```csharp
public bool IsLettuceMercenary()
{
    return this.GetTag(GAME_TAG.LETTUCE_MERCENARY) > 0;
}
```

与 Entity.cs 的 IsMercenary() 功能等效，使用 `GetTag > 0` 判断。

### Entity.cs — `ShouldUpdateActorOnChangeEntity()`（行：111-114）

```csharp
private bool ShouldUpdateActorOnChangeEntity(Network.HistChangeEntity changeEntity)
{
    return this.IsTagChanged(changeEntity, GAME_TAG.CARDTYPE)
        || base.GetTag(GAME_TAG.CARDTYPE) != (int)this.m_realTimeCardType
        || this.IsTagChanged(changeEntity, GAME_TAG.PREMIUM)
        || base.GetTag(GAME_TAG.PREMIUM) != (int)this.m_realTimePremium
        || this.IsTagChanged(changeEntity, GAME_TAG.LETTUCE_MERCENARY)
        || this.SignatureFrameWillChange(base.m_cardId, changeEntity.Entity.CardID);
}
```

当 LETTUCE_MERCENARY 变更时触发 Actor 重建，与 CARDTYPE、PREMIUM 等外观相关 tag 同级别处理。

### TooltipPanelManager.cs — 提示框设置（行：68、行：202）

```csharp
// 行 68:
bool isMercenary = card.GetEntity().HasTag(GAME_TAG.LETTUCE_MERCENARY);

// 行 202:
isMercenary = entity.HasTag(GAME_TAG.LETTUCE_MERCENARY),
```

两处检查此 tag 设为 `isMercenary` 参数，影响提示框的骨骼定位和布局。

### GAME_TAG.cs — 枚举定义（行：2035）

```csharp
LETTUCE_MERCENARY = 1665,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_CONTROLLER | 1653 | 同属佣兵模式系列——佣兵实体同时拥有 LETTUCE_MERCENARY（身份标记）和 LETTUCE_CONTROLLER（控制方 ID） |
| LETTUCE_ABILITY_OWNER | 1654 | 同属佣兵模式系列 |
| CARDTYPE | 202 | ShouldUpdateActorOnChangeEntity() 中与 LETTUCE_MERCENARY 并列检查 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 该卡牌为佣兵战纪佣兵单位 |
| 0 / 未设置 | 非佣兵单位 |

所有 864 条 CARD_TAG 记录值均为 1。
