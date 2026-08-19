# CARD_DOES_NOTHING (1075)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 3 files, 8 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

CARD_DOES_NOTHING 是一个全局抑制 tag。当实体拥有此 tag 时，客户端会跳过该卡牌的多种视觉/音效/法术特效，使其表现得像一张"空壳"卡牌——不播放入场特效、不触发常驻特效、不播放关键词特效、不播放音效、不播放出牌法术。

客户端中的 8 个消费点分布在 3 个文件中，覆盖以下特效类型：

| 抑制对象 | 文件/方法 | 效果 |
|---------|-----------|------|
| 自定义召唤法术 | Card.cs `GetBestSummonSpell()` | 不播放自定义召唤法术，降级为标准召唤 |
| 常驻特效 | Card.cs `ActivateLifetimeEffects()` | 不激活生命周期特效 |
| 关键词特效 | Card.cs `ActivateCustomKeywordEffect()` | 不激活自定义关键词法术 |
| 音效 | Card.cs `ActivateSoundSpell()` | 不播放卡牌音效 |
| 出牌音效 | Card.cs 两处 `Check_HandToPlayOrHero` / 过渡逻辑 | 在从手牌到战场/英雄的过渡中抑制出牌音效 |
| 出牌法术 | InputManager.cs `ActivatePlaySpell()` | 不打出手牌卡牌的法术特效 |
| 随从法术 | PowerProcessor.cs | 拥有此 tag 的实体不触发随从法术效果 |

纯运行时 tag——dbf 无任何记录。推测由服务端在特定条件下（如卡牌效果被沉默、反制、或某些全局光环）动态设置。从代码来看，它是一个客户端侧的"静默模式"开关，覆盖了卡牌的几乎所有视觉和听觉反馈。

### 值的来源

纯运行时——dbf 无记录。推测由服务端 power 脚本或 game entity 根据对局状态动态设置。客户端只读取，无写入。

### 生命周期

临时性标记——推测在需要抑制卡牌效果时设置，条件解除时清除。

## 代码引用

### Card.cs — `GetBestSummonSpell()` 抑制自定义召唤（行：1903）
```csharp
if (this.m_customSummonSpell != null && this.GetMagneticPlayData() == null 
    && this.GetEntity() != null 
    && !this.GetEntity().HasTag(GAME_TAG.CARD_DOES_NOTHING) 
    && !this.WillSuppressCustomSpells() 
    && !this.WillSuppressCustomSummonSpells())
```
拥有此 tag 的实体跳过自定义召唤法术，降级使用标准召唤特效。

### Card.cs — `ActivateLifetimeEffects()` 抑制常驻特效（行：2105）
```csharp
if (this.m_entity.IsSilenced() 
    || this.m_entity.HasTag(GAME_TAG.CARD_DOES_NOTHING) 
    || this.WillSuppressCustomSpells() 
    || this.WillSuppressCustomLifetimeSpells())
{
    return;
}
```
常驻特效（如持续光环的视觉表现）在实体拥有此 tag 时完全不激活。

### Card.cs — `ActivateCustomKeywordEffect()` 抑制关键词特效（行：2152）
```csharp
if (this.GetEntity() != null 
    && (this.GetEntity().HasTag(GAME_TAG.CARD_DOES_NOTHING) 
        || this.WillSuppressCustomSpells() 
        || this.WillSuppressCustomKeywordSpells()))
```
自定义关键词法术（如突袭、嘲讽的视觉特效）被抑制。

### Card.cs — `ActivateSoundSpell()` 抑制音效（行：2213）
```csharp
if (soundSpell == null 
    || this.GetEntity().HasTag(GAME_TAG.CARD_DOES_NOTHING))
{
    return false;
}
```
卡牌音效法术不播放。

### Card.cs — 手牌到战场过渡抑制出牌音效（行：7142 / 7804）
```csharp
// Check_HandToPlayOrHero (行 7142)
if (this.m_cardDef.CardDef.m_SuppressPlaySoundsOnSummon 
    || this.m_entity.HasTag(GAME_TAG.CARD_DOES_NOTHING))
{
    this.SuppressPlaySounds(true);
}

// OnActorReady 过渡逻辑 (行 7804，逻辑相同)
if (this.m_cardDef.CardDef.m_SuppressPlaySoundsOnSummon 
    || this.m_entity.HasTag(GAME_TAG.CARD_DOES_NOTHING))
{
    this.SuppressPlaySounds(true);
}
```
两处代码在卡牌从手牌进入战场/英雄区域时检查此 tag，抑制出牌音效。第一处在 `Check_HandToPlayOrHero()` 方法中，第二处在 `OnActorReady()` 的过渡逻辑分支中——两者覆盖不同的区域过渡路径但行为一致。

### InputManager.cs — `ActivatePlaySpell()` 抑制出牌法术（行：1986-1989）
```csharp
Entity entity = card.GetEntity();
if (entity.HasTag(GAME_TAG.CARD_DOES_NOTHING))
{
    return;
}
```
当玩家手动打出卡牌时，若实体拥有此 tag，不打出手牌的法术特效。

### PowerProcessor.cs — 抑制随从法术（行：1195-1198）
```csharp
if (sourceEntities.Exists((Entity e) => e != null 
    && e.HasTag(GAME_TAG.CARD_DOES_NOTHING)))
{
    return;
}
```
在 PowerProcessor 处理 power 任务列表时，检查来源实体列表中是否有任何实体拥有此 tag。若有，则跳过该批次的法术处理——卡牌不产生任何随从法术效果。

### GAME_TAG.cs — 枚举定义（行：1479）
```csharp
CARD_DOES_NOTHING = 1075,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SQUELCH_LIFETIME_EFFECTS | 1350 | 同上下文：在 `ActivateLifetimeEffects()` 中，GameEntity 也有一个类似的全局抑制 tag |
| SILENCE | 339 | 功能相似：代码中 `IsSilenced()` 检查与 CARD_DOES_NOTHING 在多个地方并列作为抑制条件。两者的区别在于沉默是正式游戏机制（修改卡牌文本），而 CARD_DOES_NOTHING 是纯客户端视觉抑制——不影响游戏逻辑，只跳过特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常——卡牌播放所有特效和音效 |
| 1 | 静默——卡牌不播放自定义召唤/常驻/关键词/音效/出牌/随从法术，表现为纯功能实体 |
