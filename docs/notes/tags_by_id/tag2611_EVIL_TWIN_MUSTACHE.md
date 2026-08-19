# EVIL_TWIN_MUSTACHE (2611)

## 机制

EVIL_TWIN_MUSTACHE 是客户端视觉效果 tag，用于在特定卡牌上显示"邪恶双子胡子"动画特效。这是纯外观 tag，不影响游戏逻辑。

调用链：客户端的 `TagVisualConfiguration` 通过 tag 变化事件（`TagDelta`）触发 `ConditionallyExecuteAction()` → `ExecuteAction()` → `ActivateStateFunction()`。在 `ActivateStateFunction` 的 switch-case 中匹配到 `TagVisualActorStateFunction.EVIL_TWIN_MUSTACHE`，根据 `isActive` 参数分发到 `Actor.ActivateEvilTwinMustache()` 或 `Actor.DeactivateEvilTwinMustache()`。

激活时，`Actor.ActivateEvilTwinMustache()` 根据卡牌的品质类型（普通/金色/钻石/异画）选择对应的胡子特效 Spell：
- `SpellType.EVIL_TWIN_MUSTACHE`（普通）
- `SpellType.EVIL_TWIN_MUSTACHE_PREMIUM`（金色）
- `SpellType.EVIL_TWIN_MUSTACHE_DIAMOND`（钻石）
- `SpellType.EVIL_TWIN_MUSTACHE_SIGNATURE`（异画）

然后播放 `SpellStateType.BIRTH`（入场动画）。

停用时，`Actor.DeactivateEvilTwinMustache()` 对所有四种品质版本播放 `ActivateSpellDeathState`（离场动画），确保无论当前品质如何，已有特效都被清理。

### 值的来源

**未确认**。tag 值来源在服务端——服务端根据特定逻辑（推测与"邪恶双子"主题的英雄皮肤或卡牌相关）设置此 tag。客户端不设置此 tag，仅响应 tag 值变化。CARD_TAG 表中无任何卡牌预设此 tag，进一步证实它是运行时动态设置的。

### 生命周期

**未确认**。推测在卡牌入场前后由服务端设置，客户端通过 `TagDelta` 事件感知 tag 变化后触发视觉特效。卡牌离场时服务端清除 tag（或设为 0），客户端播放 DEATH 动画。tag 在服务端的精确设置/清除时机不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：489）

```csharp
// Token: 0x04010A6A RID: 68202
EVIL_TWIN_MUSTACHE = 2611,
// Token: 0x04010A6B RID: 68203
SUPPRESS_EVIL_TWIN_MUSTACHE_SOUND = 3198,
```

### TagVisualConfiguration.cs — `ActivateStateFunction()`（行：402, 506-513）

```csharp
// 方法签名：行 402
private void ActivateStateFunction(TagVisualActorStateFunction stateFunction, Card card, bool isActive, TagDelta change)

// switch case：行 506-513
case TagVisualActorStateFunction.EVIL_TWIN_MUSTACHE:
    if (isActive)
    {
        card.GetActor().ActivateEvilTwinMustache();
        return;
    }
    card.GetActor().DeactivateEvilTwinMustache();
    return;
```

入口由 `ConditionallyExecuteAction()`（行 223，接收 `TagDelta change` 参数）调用 `ExecuteAction()`，后者再调用 `ActivateStateFunction()`。触发条件是 tag 值发生变化（`TagDelta`）。

### Actor.cs — `ActivateEvilTwinMustache()`（行：6988-7018）

```csharp
public Spell ActivateEvilTwinMustache()
{
    SpellType spellType;
    switch (this.m_premiumType)
    {
    default:
        spellType = SpellType.EVIL_TWIN_MUSTACHE;
        break;
    case TAG_PREMIUM.GOLDEN:
        spellType = SpellType.EVIL_TWIN_MUSTACHE_PREMIUM;
        break;
    case TAG_PREMIUM.DIAMOND:
        spellType = SpellType.EVIL_TWIN_MUSTACHE_DIAMOND;
        break;
    case TAG_PREMIUM.SIGNATURE:
        spellType = SpellType.EVIL_TWIN_MUSTACHE_SIGNATURE;
        break;
    }
    Spell spell = this.GetSpell(spellType);
    // ... 设置 Spell 属性后激活 BIRTH 状态
    spell.ActivateState(SpellStateType.BIRTH);
    return spell;
}
```

### Actor.cs — `DeactivateEvilTwinMustache()`（行：7021-7027）

```csharp
public void DeactivateEvilTwinMustache()
{
    this.ActivateSpellDeathState(SpellType.EVIL_TWIN_MUSTACHE);
    this.ActivateSpellDeathState(SpellType.EVIL_TWIN_MUSTACHE_PREMIUM);
    this.ActivateSpellDeathState(SpellType.EVIL_TWIN_MUSTACHE_SIGNATURE);
    this.ActivateSpellDeathState(SpellType.EVIL_TWIN_MUSTACHE_DIAMOND);
}
```

### TagVisualActorStateFunction.cs — 枚举（行：29）

```csharp
// Token: 0x0401158C RID: 71052
EVIL_TWIN_MUSTACHE,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_EVIL_TWIN_MUSTACHE_SOUND | 3198 | 名称暗示用于抑制此胡子特效的声音。但客户端代码中未找到此 tag 的 HasTag/GetTag/SetTag 消费代码（仅在 GAME_TAG.cs 枚举中出现），关联方式为命名推断 |

## 值语义

**类型**：布尔（客户端代码仅在 `isActive` 分支做判断，支持布尔型推断）
**CARD_TAG 记录数**：0 条（脚本查询确认，dbf 中无卡牌预设此 tag）

| 值 | 含义 |
|----|------|
| 0 或缺失 | 不显示胡子特效（触发 DeactivateEvilTwinMustache） |
| 1 | 显示邪恶双子胡子特效，品质自适应（触发 ActivateEvilTwinMustache） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 服务端在何种条件下设置此 tag（哪些卡牌/英雄会触发） | 服务端逻辑，客户端代码不可得 | 名称中的 "EVIL_TWIN" 指向术士英雄皮肤"邪恶双子"主题；CARD_TAG 中无预设记录，说明是运行时动态设置 |
| 2 | tag 在服务端的精确设置/清除时机 | 服务端逻辑 | 客户端代码展示 tag 变化事件驱动的响应机制，但服务端的判断逻辑不可得 |
| 3 | SUPPRESS_EVIL_TWIN_MUSTACHE_SOUND（3198）如何与 EVIL_TWIN_MUSTACHE 交互 | 客户端代码中未找到此 tag 的 HasTag/GetTag/SetTag 消费代码 | 仅在 GAME_TAG.cs 枚举中出现 |
