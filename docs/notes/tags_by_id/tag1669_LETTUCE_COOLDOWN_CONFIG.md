# LETTUCE_COOLDOWN_CONFIG (1669)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 4 files, 8 call sites
> `_query_dbf_tag.py` → 1184 records (CARD_TAG.json) | `_query_card_tag.py` → 1184 cards

## 机制

LETTUCE_COOLDOWN_CONFIG 存储佣兵技能的冷却回合数（配置值，非当前剩余冷却）。这是技能的静态属性——技能使用后进入冷却的回合数，由 dbf 配置。区别于 `LETTUCE_CURRENT_COOLDOWN`（1670），后者是运行时当前剩余冷却回合数。

值为正整数的冷却回合数。代码中 `if (tag == 0)` 将 0 视为"无冷却"（隐藏冷却文本），推测 0 为 EntityDef 未设置此 tag 时的默认值（从名称和代码逻辑推断）。客户端代码中此 tag 主要用于：（1）UI 展示——在卡牌上显示冷却数字；（2）升级对比——比较升级前后冷却值是否变化。写入方推测为服务端在技能触发后根据此配置值设置 `LETTUCE_CURRENT_COOLDOWN`，但客户端代码中未暴露此逻辑。

### 值的来源

dbf 静态配置，1184 张卡牌在 `CARD_TAG.json` 中有此 tag。值分布：1(948 张，占 80%)、2(195 张)、3(16)、4(1)、5(8)、10(10)、15(5)、99(1)。绝大多数技能冷却为 1 回合。值 99 推测为"几乎不冷却"或占位值（从数值推断）。

### 生命周期

对局开始时从卡牌定义加载，对局过程中不变。客户端在 OnTagsChanged 中监听此 tag 变化以触发视觉刷新（与 LETTUCE_ROLE、LETTUCE_CURRENT_COOLDOWN 同一处理分支）。UI 层有 SetTag 调用（展示用，非逻辑写入）。

## 代码引用

### Card.cs — `OnTagsChanged()`（行：2825-2827）

```csharp
if (tag == GAME_TAG.LETTUCE_ROLE || tag - GAME_TAG.LETTUCE_COOLDOWN_CONFIG <= 1)
{
    goto IL_6E;  // IL_6E: flag = true → 触发视觉刷新
}
```

在 tag 变化事件中，`tag - LETTUCE_COOLDOWN_CONFIG <= 1` 将 LETTUCE_COOLDOWN_CONFIG(1669) 和 LETTUCE_CURRENT_COOLDOWN(1670) 都纳入同一条件分支（两者编号相邻），触发视觉刷新。

### CollectionUtils.cs — `PopulateCardDataModel()`（行：524）

```csharp
cardDataModel.Cooldown = entityDef.GetTag(GAME_TAG.LETTUCE_COOLDOWN_CONFIG);
```

在构建卡牌数据模型时，将冷却配置值填入 `Cooldown` 字段，用于 UI 展示。

### CollectionUtils.cs — `PopulateAbilityModifiedValues()`（行：999）

```csharp
IsCooldownChanging = (entityDef.GetTag(GAME_TAG.LETTUCE_COOLDOWN_CONFIG) != entityDef2.GetTag(GAME_TAG.LETTUCE_COOLDOWN_CONFIG)),
```

比较升级前后的冷却配置，判断升级是否改变了冷却值。用于在 UI 中高亮变化的属性。

### CollectionUtils.cs — `PopulateAbilityModifiedValues()`（从 CardDataModel）（行：1021）

```csharp
lettuceAbilityModifiedValuesDataModel.IsHealthChanging = (CollectionUtils.GetCardTagValue(baseCard, GAME_TAG.LETTUCE_COOLDOWN_CONFIG) != CollectionUtils.GetCardTagValue(upgradeCard, GAME_TAG.LETTUCE_COOLDOWN_CONFIG));
```

同上逻辑，但从已构建的 CardDataModel 读取。注意此处有 bug——结果被写入 `IsHealthChanging` 而非 `IsCooldownChanging`（但这是项目已有代码的问题，不影响 tag 语义分析）。

### Hearthstone/UI/Card.cs — 展示层 SetTag（行：1370）

```csharp
entityDef2.SetTag(GAME_TAG.LETTUCE_COOLDOWN_CONFIG, this.m_displayedCooldown);
```

在 UI 展示卡牌时，将展示用的冷却值写入克隆的 EntityDef。这是展示层设置，不参与对局逻辑。

### Hearthstone/UI/Card.cs — 构建期望数据（行：1605）

```csharp
desiredDataModelData.DesiredCooldown = entityDef.GetTag(GAME_TAG.LETTUCE_COOLDOWN_CONFIG);
```

在构建卡牌期望展示数据时读取冷却配置。

### LettuceAbilityActor.cs — `UpdateCooldownConfigText()`（Entity 版本）（行：166-178）

```csharp
private void UpdateCooldownConfigText(Entity entity)
{
    if (this.m_cooldownConfigText == null)
    {
        return;
    }
    int tag = entity.GetTag(GAME_TAG.LETTUCE_COOLDOWN_CONFIG);
    if (tag == 0)
    {
        this.m_cooldownConfigText.Text = string.Empty;
        return;
    }
    this.m_cooldownConfigText.Text = tag.ToString();
}
```

在技能卡牌 Actor 上显示冷却配置数字。值为 0 时隐藏文本。

### LettuceAbilityActor.cs — `UpdateCooldownConfigText()`（EntityDef 版本）（行：182-195）

```csharp
private void UpdateCooldownConfigText(EntityDef entityDef)
{
    if (this.m_cooldownConfigText == null)
    {
        return;
    }
    int tag = entityDef.GetTag(GAME_TAG.LETTUCE_COOLDOWN_CONFIG);
    if (tag == 0)
    {
        this.m_cooldownConfigText.Text = string.Empty;
        return;
    }
    this.m_cooldownConfigText.Text = tag.ToString();
}
```

与 Entity 版本逻辑相同，从 EntityDef 读取。两个版本在 `UpdateTextComponents` / `UpdateTextComponentsDef` 中分别调用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_CURRENT_COOLDOWN | 1670 | 当前剩余冷却。CONFIG 是静态配置值，CURRENT 是运行时动态值。两者编号相邻（1669/1670），在 Card.OnTagsChanged 中共享条件分支 |
| LETTUCE_ROLE | 1666 | 同在 OnTagsChanged 同一条件分支，同为佣兵能力显示系统 tag |
| LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY | 1697 | 同在佣兵能力 Actor 显示更新路径中 |
| COST | 48 | 冷却值在 CollectionUtils 中与费用（COST）一起读取，同为卡牌数值属性 |

## 值语义

**类型**：数值（正整数，冷却回合数）

| 值 | 含义 | 卡牌数量 |
|----|------|----------|
| 0 | 无冷却（可连续使用） | 未在 dbf 中出现 |
| 1 | 冷却 1 回合 | 948 (80%) |
| 2 | 冷却 2 回合 | 195 |
| 3 | 冷却 3 回合 | 16 |
| 4 | 冷却 4 回合 | 1 |
| 5 | 冷却 5 回合 | 8 |
| 10 | 冷却 10 回合 | 10 |
| 15 | 冷却 15 回合 | 5 |
| 99 | 推测为永久冷却/占位（从数值推断） | 1 |

**dbf**：CARD_TAG.json 1184 条记录。值集中在 1-5，绝大多数技能（80%）冷却为 1 回合。极少数高冷却（10/15）和异常值（99）可能对应特殊机制或 Boss 技能。
