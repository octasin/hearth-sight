# FORCE_NO_CUSTOM_SUMMON_SPELLS (1614)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

控制卡牌是否应抑制自定义召唤法术特效（custom summon spells——随从入场时播放的特殊召唤动画）。当 GameEntity、当前玩家控制器（Controller）或实体本身拥有此 tag 时，卡牌不会播放自定义的召唤视觉效果。

`Card.cs` 的 `WillSuppressCustomSummonSpells()` 方法在三个层级独立检查此 tag：首先检查当局 GameEntity，其次检查当前卡牌的控制器，最后检查卡牌实体自身。三个检查层级通过 `||` 连接，各自独立判断，任一层级满足即返回 true。

该方法与两个平行的抑制方法结构一致且相互独立：`WillSuppressCustomLifetimeSpells()`（检查 FORCE_NO_CUSTOM_LIFETIME_SPELLS，抑制生命周期特效）和 `WillSuppressCustomKeywordSpells()`（检查 FORCE_NO_CUSTOM_KEYWORD_SPELLS，抑制关键词特效）。三者各自独立判断，组成一个强制抑制法术特效的 tag 系列。

### 值的来源

此 tag 无 dbf 记录。推测由服务端在特定游戏模式或场景下运行时设置，或作为 aura 效果动态应用。写入方未在客户端代码中。

### 生命周期

推测在对局中由服务端动态控制。客户端仅读取，不修改。

## 代码引用

### Card.cs — `WillSuppressCustomSummonSpells()`（行：1037-1041）

```csharp
public bool WillSuppressCustomSummonSpells()
{
    GameState gameState = GameState.Get();
    return (gameState != null && gameState.GetGameEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SUMMON_SPELLS))
        || this.GetController().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SUMMON_SPELLS)
        || this.GetEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SUMMON_SPELLS);
}
```

三层级检查：GameEntity → Controller → Entity。任一满足即抑制自定义召唤法术特效。

### GAME_TAG.cs — 枚举定义（行：1483）

```csharp
FORCE_NO_CUSTOM_SUMMON_SPELLS = 1614,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORCE_NO_CUSTOM_LIFETIME_SPELLS | 1613 | 同系列 FORCE_NO_CUSTOM_*_SPELLS tag，WillSuppressCustomLifetimeSpells() 中以相同三层级模式检查，抑制生命周期法术特效 |
| FORCE_NO_CUSTOM_KEYWORD_SPELLS | 1615 | 同上，WillSuppressCustomKeywordSpells() 中也用相同模式，抑制关键词法术特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 抑制自定义召唤法术特效 |
| 0 / 未设置 | 不抑制，正常播放召唤法术 |

dbf 无记录——推测为纯运行时 tag。
