# GIGANTIFY (3399)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 6 records (CARD_TAG 5 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 5 cards

## 机制

GIGANTIFY 是炉石传说中"巨人化"关键词。带有此关键词的随从在被打出后，会在手牌中生成一个缩小版/替代版卡牌（类似 Twinspell / Miniaturize 机制）。客户端代码展示了两类消费模式：

1. **On-play replacement 排除**：在 Card.cs 的两个 on-play replacement 处理路径中（`AddCardToHandAfterMillingExistingCard` 和 `CreateOnPlayReplacementCard`），检查 creator 实体是否具有 GIGANTIFY，且当前实体是否**不是**被 GIGANTIFY 创建的。如果 creator 有 GIGANTIFY 但当前实体不具有 `CREATED_BY_GIGANTIFY`，则跳过 replacement 效果处理。这与 MINIATURIZE 的逻辑完全平行——两者都是"打出后生成替代卡"机制。
2. **Spell type 判定**：在 `TwinspellHoldSpell.GetSpellType()` 中，GIGANTIFY 与 MINIATURIZE 共享同一个代码分支——如果原始法术实体有 GIGANTIFY，使用 `GIGANTIFY_PENDING` 法术类型，否则回退到 `TWINSPELLPENDING`。这表明 GIGANTIFY 的客户端法术视觉处理复用了 Twinspell 框架。

dbf 中 5 张卡牌持有此 tag，值均为 1。KEYWORD_TEXT 提供关键词文本定义（"Gigantify"）。写入方未在客户端代码中（tag 值由 dbf 静态预设，运行时由服务端管理卡牌生成逻辑）。

### 值的来源

dbf 静态表（CARD_TAG）。5 张卡牌预设值为 1。KEYWORD_TEXT 提供面向玩家的关键词文本。运行时替代卡牌（具有 `CREATED_BY_GIGANTIFY` 的版本）的 tag 值可能由服务端 power 脚本设置。

### 生命周期

初始值来自 dbf，对局中由服务端管理——替代卡牌的创建和 tag 设置均在服务端完成。客户端仅读取 GIGANTIFY 用于 UI 判断（是否显示替换过渡特效、选择哪个法术图标）。

## 代码引用

### Card.cs — `AddCardToHandAfterMillingExistingCard()`（行：7014）
```csharp
Entity entity = GameState.Get().GetEntity(this.m_entity.GetTag(GAME_TAG.CREATOR));
bool flag = entity != null && entity.HasReplacementsWhenPlayed() && this.m_entity.HasTag(GAME_TAG.CREATED_AS_ON_PLAY_REPLACEMENT);
if (entity != null && entity.IsMinion())
{
    if (entity.HasTag(GAME_TAG.MINIATURIZE) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
    {
        flag = false;
    }
    if (entity.HasTag(GAME_TAG.GIGANTIFY) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_GIGANTIFY))
    {
        flag = false;
    }
}
if (flag)
{
    this.m_transitionStyle = ZoneTransitionStyle.INSTANT;
    this.ActivateHandSpawnSpell();
    // ...
}
```

当卡牌因 on-play replacement 被打出后进入手牌时，检查 creator 的 GIGANTIFY 状态。如果 creator 有 GIGANTIFY 但当前卡牌不是由 GIGANTIFY 创建的，则跳过即时过渡特效（该特效由真正的替代卡触发）。

### Card.cs — `CreateOnPlayReplacementCard()`（行：7683）
```csharp
Entity entity = GameState.Get().GetEntity(this.m_entity.GetTag(GAME_TAG.CREATOR));
bool flag7 = entity != null && entity.HasReplacementsWhenPlayed() && this.m_entity.HasTag(GAME_TAG.CREATED_AS_ON_PLAY_REPLACEMENT);
if (entity != null && entity.IsMinion())
{
    if (entity.HasTag(GAME_TAG.MINIATURIZE) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
    {
        flag7 = false;
    }
    if (entity.HasTag(GAME_TAG.GIGANTIFY) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_GIGANTIFY))
    {
        flag7 = false;
    }
}
if (flag7)
{
    this.m_transitionStyle = ZoneTransitionStyle.INSTANT;
    this.ActivateHandSpawnSpell();
    // ...
}
```

与上一引用点逻辑完全相同——两个方法都是 on-play replacement 的变体。GIGANTIFY 与 MINIATURIZE 在两处完全平行处理。

### TwinspellHoldSpell.cs — `GetSpellType()`（行：56）
```csharp
else if (this.m_originalSpellEntity != null)
{
    if (this.m_originalSpellEntity.HasTag(GAME_TAG.MINIATURIZE))
    {
        result = SpellType.MINIATURIZE_PENDING;
    }
    else if (this.m_originalSpellEntity.HasTag(GAME_TAG.GIGANTIFY))
    {
        result = SpellType.GIGANTIFY_PENDING;
    }
    else
    {
        result = SpellType.TWINSPELLPENDING;
    }
}
```

TwinspellHoldSpell 是手牌中显示"双子法术待使用"状态的视觉组件。GIGANTIFY 的 pending 图标复用了 Twinspell 的框架——如果实体有 GIGANTIFY，使用专用图标；否则用默认 Twinspell 图标。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MINIATURIZE | 3318 | 同类机制——"微型化"，在 Card.cs 和 TwinspellHoldSpell 中与 GIGANTIFY 完全平行处理 |
| CREATED_BY_GIGANTIFY | 3434 | GIGANTIFY 生成的替代卡牌标记——用于区分"原始 GIGANTIFY 随从"和"GIGANTIFY 创建的替代品" |
| CREATED_BY_MINIATURIZE | 3433 | MINIATURIZE 版本的对应标记——与 GIGANTIFY 平行 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不具有巨人化关键词 |
| 1 | 具有巨人化——打出后会在手牌中生成替代卡牌 |
