# LETTUCE_CURRENT_COOLDOWN (1670)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 6 call sites
> `_query_dbf_tag.py` → 8 records (CARD_TAG.json) | `_query_card_tag.py` → 8 cards

## 机制

LETTUCE_CURRENT_COOLDOWN 存储佣兵技能当前剩余的冷却回合数。区别于 `LETTUCE_COOLDOWN_CONFIG`（1669）——CONFIG 是静态配置（"冷却 N 回合"），CURRENT 是运行时动态值（"还剩 N 回合"）。技能使用后 CURRENT 被设为 CONFIG 的值，每回合递减，减到 0 后技能可再次使用。

客户端代码对此 tag 有三类消费：（1）视觉状态——冷却中显示沙漏图标、变灰边框、隐藏速度翼；（2）技能托盘布局——冷却中的技能卡牌位置变化（socketed vs shown 位置）；（3）错误提示——尝试使用冷却中的技能时显示剩余回合数。写入方未在客户端代码中——冷却值的递减和清零由服务端控制。

### 值的来源

运行时由服务端维护。CARD_TAG.json 中有 8 条记录（值 1 或 2），推测这些是初始状态或 dbf 默认值。此 tag 的实际值在对局中随回合动态变化。

### 生命周期

对局中动态变化：技能使用后设为冷却配置值，每回合递减，减到 0 后技能可用。客户端在 `OnTagsChanged` 中监听变化（与 LETTUCE_COOLDOWN_CONFIG 共享条件分支），触发视觉刷新。

## 代码引用

### LettuceAbilityActor.cs — `UpdateMedallionCooldownState()`（行：42-69）

```csharp
private void UpdateMedallionCooldownState()
{
    if (this.m_entity == null)
    {
        return;
    }
    if (!this.m_updateVisualsOnCooldown)
    {
        return;
    }
    Renderer component = this.m_portraitMesh.GetComponent<Renderer>();
    if (this.m_entity.HasTag(GAME_TAG.LETTUCE_CURRENT_COOLDOWN))
    {
        if (this.m_hourglassObject != null)
        {
            this.m_hourglassObject.SetActive(true);
        }
        this.m_costTextMesh.gameObject.SetActive(false);
        component.GetMaterial(this.m_portraitFrameMatIdx).color = this.m_cooldownFrameColor;
        return;
    }
    if (this.m_hourglassObject != null)
    {
        this.m_hourglassObject.SetActive(false);
    }
    this.m_costTextMesh.gameObject.SetActive(true);
    component.GetMaterial(this.m_portraitFrameMatIdx).color = Color.white;
}
```

冷却视觉状态控制：有 CURRENT_COOLDOWN 时显示沙漏图标、隐藏费用文字、边框变为冷却色；无冷却时恢复常规显示。

### LettuceAbilityActor.cs — `UpdateSpeedWingState()`（行：72-88）

```csharp
private void UpdateSpeedWingState()
{
    if (this.m_speedWing == null)
    {
        return;
    }
    bool active = true;
    if (this.m_updateVisualsOnCooldown && this.m_entity != null
        && this.m_entity.HasTag(GAME_TAG.LETTUCE_CURRENT_COOLDOWN))
    {
        active = false;
    }
    if (this.AbilityIsPassiveOrStartOfGame())
    {
        active = false;
    }
    this.m_speedWing.SetActive(active);
}
```

冷却中隐藏速度翼（speed wing）——速度翼是技能卡牌上显示速度数值（COST）的 UI 组件（LettuceAbilityActor 中 m_speedWing 与 m_costTextMesh 在同一显示更新路径）。冷却期间速度翼隐藏。被动技能和开场技能也隐藏速度翼（与冷却无关，见 LETTUCE_PASSIVE_ABILITY 1671）。

### LettuceAbilityActor.cs — `UpdateCurrentCooldownText()`（Entity 版本）（行：134-146）

```csharp
private void UpdateCurrentCooldownText(Entity entity)
{
    if (this.m_currentCooldownText == null)
    {
        return;
    }
    int tag = entity.GetTag(GAME_TAG.LETTUCE_CURRENT_COOLDOWN);
    if (tag == 0)
    {
        this.m_currentCooldownText.Text = string.Empty;
        return;
    }
    this.m_currentCooldownText.Text = tag.ToString();
}
```

显示当前剩余冷却数字。值为 0（无冷却）时清空文本。

### LettuceAbilityActor.cs — `UpdateCurrentCooldownText()`（EntityDef 版本）（行：150-163）

```csharp
private void UpdateCurrentCooldownText(EntityDef entityDef)
{
    if (this.m_currentCooldownText == null)
    {
        return;
    }
    int tag = entityDef.GetTag(GAME_TAG.LETTUCE_CURRENT_COOLDOWN);
    if (tag == 0)
    {
        this.m_currentCooldownText.Text = string.Empty;
        return;
    }
    this.m_currentCooldownText.Text = tag.ToString();
}
```

与 Entity 版本逻辑相同，从 EntityDef 读取。两个版本在 `UpdateTextComponents` / `UpdateTextComponentsDef` 中分别调用。

### MercenariesAbilityTray.cs — `SetAbilityBonePositionByTags()`（行：254-259）

```csharp
if (abilityCard.GetEntity().HasTag(GAME_TAG.LETTUCE_CURRENT_COOLDOWN))
{
    abilityBoneMapping.m_abilityBone.localPosition = abilityBoneMapping.m_socketedPosition.localPosition;
    return;
}
abilityBoneMapping.m_abilityBone.localPosition = abilityBoneMapping.m_shownPosition.localPosition;
```

技能卡牌在冷却中时位置变化：冷却中的技能移到 "socketed" 位置（缩回/凹入），正常可用的技能在 "shown" 位置（展开/可见）。

### PlayErrors.cs — REQ_NOT_IN_COOLDOWN 错误提示（行：588-593）

```csharp
case PlayErrors.ErrorType.REQ_NOT_IN_COOLDOWN:
{
    int tag2 = errorSource.GetTag(GAME_TAG.LETTUCE_CURRENT_COOLDOWN);
    return GameStrings.Format("GAMEPLAY_PlayErrors_REQ_NOT_IN_COOLDOWN", new object[]
    {
        tag2
    });
}
```

当玩家尝试使用仍在冷却中的技能时，读取当前剩余冷却值并格式化为错误提示文字（如"还需等待 N 回合"）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_COOLDOWN_CONFIG | 1669 | 静态冷却配置值。技能使用后 CURRENT 被设为 CONFIG 的值。两者编号相邻，在 Card.OnTagsChanged 中共享条件分支 |
| LETTUCE_PASSIVE_ABILITY | 1671 | 同在 LettuceAbilityActor.UpdateSpeedWingState() 中，被动技能也隐藏速度翼 |
| LETTUCE_START_OF_GAME_ABILITY | - | 同在 AbilityIsPassiveOrStartOfGame() 中，开场技能也隐藏速度翼 |
| LETTUCE_ROLE | 1666 | 同在 Card.OnTagsChanged 条件分支，同为佣兵系统 tag |

## 值语义

**类型**：数值（正整数，剩余冷却回合数）

| 值 | 含义 |
|----|------|
| 0 | 无冷却——技能可用（无沙漏、费用文字正常显示、边框白色、速度翼显示） |
| >0 | 冷却中——剩余 N 回合（沙漏显示、费用文字隐藏、边框变色、速度翼隐藏、技能缩回位置） |

**dbf**：CARD_TAG.json 仅 8 条记录（值分布：1→2 张，2→6 张）。推测这些为初始预设值，运行时冷却由服务端动态计算。并非每张技能卡都有 dbf 记录——大部分技能的 CURRENT_COOLDOWN 值完全由运行时决定。
