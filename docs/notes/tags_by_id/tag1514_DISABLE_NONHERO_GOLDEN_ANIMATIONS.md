# DISABLE_NONHERO_GOLDEN_ANIMATIONS (1514)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 设置在酒馆战棋的全局游戏实体（GameEntity）上，控制非英雄卡牌的金色动画是否被禁用。客户端在 `Actor.IsPremiumPortraitEnabled()` 中检查 GameEntity 上的此 tag：若为 true 且当前 actor 对应的实体不是英雄卡牌，则禁用金色效果（`IsPremiumPortraitEnabled()` 返回 false，阻止金色肖像/动画的渲染）。

从名称推断，该 tag 用于性能优化场景——在随从密集的模式中，禁用非英雄随从的金色动画可以减少 GPU 负载。英雄卡牌不受影响。注意 `IsPremiumPortraitEnabled()` 是通用 Actor 方法，不含模式判断——任何模式下 GameEntity 有此 tag 即生效，推测不仅限于酒馆战棋。此外该方法还有 `isVeryLowQualityDevice()` 条件（低配设备同样禁用金色），与此 tag 独立并行。

写入方未在客户端代码中暴露，推测由服务端根据对局模式或设备性能设置。dbf 无静态配置记录。

## 代码引用

### Actor.cs — `IsPremiumPortraitEnabled()`（行：2682-2691）

```csharp
protected virtual bool IsPremiumPortraitEnabled()
{
    GameEntity gameEntityIfAllowed = this.GetGameEntityIfAllowed();
    if (gameEntityIfAllowed != null && gameEntityIfAllowed.HasTag(GAME_TAG.DISABLE_NONHERO_GOLDEN_ANIMATIONS) && (this.m_entityDef == null || !this.m_entityDef.IsHero()) && (this.m_entity == null || !this.m_entity.IsHero()))
    {
        return false;
    }
    global::CardDef cardDef = this.m_cardDefHandle.Get(this.m_premiumType);
    return !(cardDef == null) && string.IsNullOrEmpty(cardDef.m_LegendaryModel) && this.m_graphicsManager != null && !this.m_graphicsManager.isVeryLowQualityDevice();
}
```

检查逻辑：(1) GameEntity 是否有此 tag；(2) 当前卡牌是否为英雄——英雄卡牌即使有此 tag 也不受影响，仍可显示金色效果。非英雄卡牌（随从、法术等）在 tag 为 true 时返回 false 禁用金色。

### GAME_TAG.cs — 枚举定义（行：61）

```csharp
DISABLE_NONHERO_GOLDEN_ANIMATIONS = 1514,
```

## 关联 tag

无明确关联 tag——此 tag 在 `IsPremiumPortraitEnabled()` 中独立检查，不与其他 tag 联动。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不禁用，非英雄随从正常显示金色动画 |
| 1 | 禁用非英雄卡牌的金色动画（英雄卡牌不受影响） |

dbf 无记录——纯运行时 tag，设置在 GameEntity 上。推测由服务端按对局模式设置。
