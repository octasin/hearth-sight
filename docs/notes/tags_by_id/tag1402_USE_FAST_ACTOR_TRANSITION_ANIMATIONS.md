# USE_FAST_ACTOR_TRANSITION_ANIMATIONS (1402)

## 机制

此 tag 设置在 GameEntity 上，控制卡牌是否使用快速过渡动画。当对局实体携带此 tag（且值 > 0）时，客户端跳过完整的卡牌入场/过渡动画，改用快速的简化版本，以提升性能和响应速度。

在 Card.cs 中多处使用，影响以下过渡类型的动画选择：
- **入场召唤**（`DetermineSummonInSpell_HandToPlay`）：选择快速版召唤法术类型。
- **TWINSPELL 入场**：TWINSPELL 和替代物入场时，若 tag 值 > 0 则使用 `TWINSPELL_SUMMON_IN_FAST` 而非标准版。
- **手牌过渡**（Play-to-Hand）：多处 `DoPlayToHandTransition` 调用中传递 `useFastAnimations` 参数控制动画速度。
- **替代 actor 过渡**：actor 替换时的过渡动画同样受此 tag 控制。

所有消费点使用相同的判断模式：`GameState.Get().GetGameEntity().GetTag(GAME_TAG.USE_FAST_ACTOR_TRANSITION_ANIMATIONS) > 0`。

### 值的来源

CARD_TAG 中无记录（0 条）。此 tag 由游戏逻辑在需要加速动画的场景（如大量随从同时入场、回放、重连恢复）中设置。

### 生命周期

推测在需要加速动画的阶段开始时设置，阶段结束后清除。客户端每次执行卡牌过渡时实时检查当前值。

## 代码引用

### Card.cs — `DetermineSummonInSpell_HandToPlay()`（行：1916-1918）
```csharp
GameState gameState = GameState.Get();
bool useFastAnimations = gameState != null && gameState.GetGameEntity().HasTag(GAME_TAG.USE_FAST_ACTOR_TRANSITION_ANIMATIONS);
SpellType spellType = this.m_cardDef.CardDef.DetermineSummonInSpell_HandToPlay(this, useFastAnimations);
```
入场召唤时，若 GameEntity 有此 tag，传入 `useFastAnimations=true` 选择快速版召唤法术。

### Card.cs — TWINSPELL 入场判断（行：4746-4758）
```csharp
result = ((GameState.Get().GetGameEntity().GetTag(GAME_TAG.USE_FAST_ACTOR_TRANSITION_ANIMATIONS) > 0) 
    ? SpellType.TWINSPELL_SUMMON_IN_FAST : SpellType.TWINSPELL_SUMMON_IN);
// ...
flag = (GameState.Get().GetGameEntity().GetTag(GAME_TAG.USE_FAST_ACTOR_TRANSITION_ANIMATIONS) > 0);
result = (flag ? SpellType.TWINSPELL_SUMMON_IN_FAST : SpellType.TWINSPELL_SUMMON_IN);
```
TWINSPELL 随从入场和替代物入场时，检查 tag 值 > 0 决定是否使用快速版动画。

### Card.cs — 手牌过渡（行：7198、7870、8217）
```csharp
bool useFastAnimations = GameState.Get().GetGameEntity().GetTag(GAME_TAG.USE_FAST_ACTOR_TRANSITION_ANIMATIONS) > 0;
if (this.DoPlayToHandTransition(oldActor, false, useFastAnimations))
```
多处手牌过渡操作中读取此 tag 决定动画速度。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| (无直接关联 tag) | — | 未找到与此 tag 直接协同使用的其他 tag |

## 值语义

**类型**：数值（作为布尔使用，> 0 即启用）

| 值 | 含义 |
|----|------|
| 0 或未设置 | 使用标准卡牌过渡动画 |
| 1（或任何 > 0） | 使用快速简化版过渡动画 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 哪些具体场景触发此 tag | 客户端仅消费，无设置逻辑 | 推测用于大量随从同时入场、回放、重连等性能敏感场景 |
| 2 | 快速动画与标准动画的具体区别 | 客户端代码中通过 SpellType 枚举选择不同法术，无动画内容定义 | `TWINSPELL_SUMMON_IN_FAST` vs `TWINSPELL_SUMMON_IN` 是两个不同的枚举值 |
