# BACON_OMIT_WHEN_OUT_OF_ROTATION (2387)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_OMIT_WHEN_OUT_OF_ROTATION 是酒馆战棋英雄皮肤系统中的一个过滤标记。它控制英雄皮肤在"轮换外"状态下的显示行为：持有此 tag 的英雄皮肤，在轮换休息（Resting）状态下会从收藏界面的皮肤列表中隐藏，除非玩家使用了特定的筛选模式（非默认模式）。

客户端在 `CollectibleCardBaconHeroesFilter.cs` 的皮肤过滤逻辑中使用此 tag。当英雄皮肤处于 Resting 轮换状态时，系统检查皮肤是否持有此 tag——如果没有此 tag，即使处于 Resting 状态也仍然显示（保留可见性）；如果持有此 tag 且筛选模式为默认，则隐藏该皮肤。

### 值的来源

dbf 无直接记录（`_query_dbf_tag.py` → 0 records）。推测此 tag 的值由服务端根据英雄皮肤的轮换状态动态设置，或通过其他未包含 `m_tagId` 字段的 dbf 机制间接控制。客户端只读取此 tag。

### 生命周期

由服务端在皮肤轮换状态改变时写入，对局开始前已确定。客户端在构建收藏界面的英雄皮肤列表时读取此 tag 做过滤决策。

## 代码引用

### CollectibleCardBaconHeroesFilter.cs — 皮肤过滤（行：52）

```csharp
if ((BaconHeroSkinUtils.GetBattleGroundsHeroRotationType(cardRecord, entityDef2)
        != BaconHeroSkinUtils.RotationType.Resting
    || (heroSkinFilterMode
        != CollectionUtils.BattlegroundsHeroSkinFilterMode.DEFAULT
        && !entityDef.HasTag(GAME_TAG.BACON_OMIT_WHEN_OUT_OF_ROTATION)))
    && (heroSkinFilterMode
        != CollectionUtils.BattlegroundsHeroSkinFilterMode.DEFAULT
        || RewardTrackManager.Get().HasBattlegroundsPreviewHeroes()
        || BaconHeroSkinUtils.GetBattleGroundsHeroRotationType(cardRecord, entityDef2)
            != BaconHeroSkinUtils.RotationType.Preview))
```

复杂的过滤条件，核心逻辑：
1. 如果皮肤轮换类型不是 Resting → 显示
2. 如果是 Resting 且筛选模式非默认 → 检查实体是否持有 `BACON_OMIT_WHEN_OUT_OF_ROTATION`：如果持有则隐藏（`!HasTag` 为 false，不满足条件）
3. 如果筛选模式为默认 → 检查是否有预览英雄权限或轮换类型非 Preview

简而言之：持有此 tag 的英雄皮肤在默认筛选模式下且处于 Resting 轮换状态时会被隐藏。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|

无明确关联 tag（`BACON_FREEZE_TOOLTIP` 和 `BACON_PREMIUM_FREE_REROLLS` 在枚举中位置相邻但无代码级交互）。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 该英雄皮肤在轮换休息时应从默认筛选中隐藏 |
| 0 或不存在 | 该皮肤即使轮换休息也保持可见 |

## dbf

dbf 无记录。此 tag 可能由服务端根据轮换规则动态设置，或通过其他未直接关联 `m_tagId` 的 dbf 机制间接控制。
