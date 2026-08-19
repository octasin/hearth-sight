# BACON_OVERRIDE_BG_COST (2437)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 5 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_OVERRIDE_BG_COST 用于覆盖酒馆战棋中随从的购买费用显示。正常情况下，战棋随从的金币费用统一为 3（酒馆等级），但某些效果（如英雄技能、任务奖励）可以改变特定随从的购买费用。此 tag 存储被覆盖后的费用数值。

客户端在多个位置使用此 tag：

1. **费用文本显示**（`Actor.cs`）：如果随从持有此 tag，用其值替代默认费用（3）；再减去 `BACON_REDUCE_BUY_COST` 的折扣得到最终显示费用。
2. **费用隐藏判断**（`Actor.cs`）：在 `ShouldHideCost()` 中，检查实体是否持有此 tag 或 `BACON_REDUCE_BUY_COST`，以决定是否展示"费用已被修改"的特殊 UI。
3. **金币图标控制**（`Actor.cs`）：在战棋 UI 中，持有此 tag 且处于商店阶段时，显示覆盖费用对应的金币图标。
4. **购买语音触发**（`ChoiceCardMgr.cs`）：在计算特殊货币折扣时，从购买费用中减去此 tag 的值以判断是否触发购买语音。
5. **Tag 变更处理**（`Card.cs`）：当此 tag 变化时，触发 UI 标签刷新（`goto IL_4F7` 路径）。

写入方未在客户端代码中——推测服务端在特定效果触发时写入此 tag。

### 值的来源

值由服务端动态写入，取决于当前对局中影响随从购买费用的效果（如英雄技能减费、任务奖励等）。无 dbf 静态配置。

### 生命周期

对局中随效果触发而变化。当购买某随从的费用被修改时，服务端设置此 tag。费用恢复后，服务端可能清除此 tag。客户端持续读取以实时更新费用显示。

## 代码引用

### Actor.cs — 费用隐藏判断 `ShouldHideCost()`（行：3570）

```csharp
bool flag2 = flag && entity.IsMinion() && gameEntity != null
    && gameEntity.IsInBattlegroundsShopPhase()
    && entity.HasTag(GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST)
    && entity.GetControllerSide() != Player.Side.FRIENDLY
    && (entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST)
        || entity.HasTag(GAME_TAG.BACON_REDUCE_BUY_COST));
```

在 `ShouldHideCost()` 方法中，判断是否应该隐藏标准费用显示。当随从在商店阶段、持有 `BACON_SHOW_OVERRIDEN_MINION_COST` 且对手方控制时，若有 `BACON_OVERRIDE_BG_COST` 或 `BACON_REDUCE_BUY_COST`，则进入覆盖费用显示逻辑（隐藏标准费用，显示修改后的费用）。

### Actor.cs — 费用数值覆盖（行：3625）

```csharp
if (GameMgr.Get().IsBattlegrounds() && this.m_entity.IsMinion())
{
    num = (this.m_entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST)
        ? this.m_entity.GetTag(GAME_TAG.BACON_OVERRIDE_BG_COST)
        : 3);
    num -= this.m_entity.GetTag(GAME_TAG.BACON_REDUCE_BUY_COST);
    num = ((num < 0) ? 0 : num);
}
```

在战棋模式下计算随从费用显示值：如果持有 `BACON_OVERRIDE_BG_COST`，用其值替代默认费用 3；然后减去 `BACON_REDUCE_BUY_COST`（额外折扣），结果不低于 0。这就是玩家在 UI 上看到的最终购买费用。

### Actor.cs — 金币图标可见性（行：4876）

```csharp
bool flag9 = gameEntity != null
    && !gameEntity.IsInBattlegroundsCombatPhase()
    && this.m_entity != null
    && this.m_entity.HasTag(GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST)
    && (this.m_entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST)
        || this.m_entity.HasTag(GAME_TAG.BACON_REDUCE_BUY_COST));
this.m_baconCoinObject.SetActive(!flag5 && !flag6
    && (flag7 || (flag9 && flag8
        && this.m_entity != null
        && this.m_entity.GetControllerSide() == Player.Side.OPPOSING)));
```

控制战棋金币图标的显示/隐藏。在非战斗阶段、持有 `BACON_SHOW_OVERRIDEN_MINION_COST` 且有 `BACON_OVERRIDE_BG_COST` 或 `BACON_REDUCE_BUY_COST` 时，对手方的随从展示金币图标（让自己可以看到对手随从的费用修改）。

### Card.cs — tag 变更分支（行：3205）

```csharp
if (tag - GAME_TAG.BACON_OVERRIDE_BG_COST > 1)
{
    goto IL_A24;
}
goto IL_4F7;
```

在 Card 的 tag 变更回调中，当 tag 在 `BACON_OVERRIDE_BG_COST` 到 `BACON_OVERRIDE_BG_COST + 1` 范围内时（即此 tag 本身及其相邻 tag），跳转到 `IL_4F7` 标签处理 UI 标签更新（刷新费用显示等）。此逻辑与 `LOCATION_ACTION_COOLDOWN` 的处理在同一段代码中。

### ChoiceCardMgr.cs — 购买语音判断（行：1272）

```csharp
if (friendlySidePlayer.GetTag(GAME_TAG.BACON_ALT_TAVERN_COUNT)
    - friendlySidePlayer.GetTag(GAME_TAG.BACON_ALT_TAVERN_COUNT_USED)
    - boughtEntity.GetTag(GAME_TAG.BACON_OVERRIDE_BG_COST) <= 0)
{
    return;
}
```

在播放购买语音之前，检查特殊货币是否足够：当前持有的特殊货币 - 已使用的特殊货币 - 购买费用覆盖值。如果结果 ≤ 0（货币不足），则不播放购买语音。此处的 `GetTag(BACON_OVERRIDE_BG_COST)` 读取购买费用覆盖值用于计算。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_REDUCE_BUY_COST | 2438 | 费用折扣 tag——最终费用 = OVERRIDE_BG_COST - REDUCE_BUY_COST |
| BACON_SHOW_OVERRIDEN_MINION_COST | 3973 | 前置条件——只有持有此 tag 时，覆盖费用逻辑才生效 |
| BACON_ALT_TAVERN_COIN | 4443 | 特殊货币——ChoiceCardMgr 中与 OVERRIDE_BG_COST 共同计算 |
| BACON_ALT_TAVERN_COIN_USED | 4444 | 已用特殊货币——ChoiceCardMgr 中与 OVERRIDE_BG_COST 共同计算 |
| BACON_COSTS_HEALTH_TO_BUY | 2911 | Actor 金币图标逻辑中与 OVERRIDE_BG_COST 互斥的付费方式 tag |

## 值语义

**类型**：数值（费用值）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无费用覆盖，使用默认费用（3） |
| >0 | 覆盖后的购买费用（实际显示 = 此值 - BACON_REDUCE_BUY_COST，最低为 0） |

## dbf

dbf 无记录——此 tag 为纯运行时 tag，由服务端根据对局中影响随从费用的效果动态写入，不在静态数据表中配置。
