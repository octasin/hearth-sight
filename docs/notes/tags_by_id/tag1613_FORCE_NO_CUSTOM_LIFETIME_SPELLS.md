# FORCE_NO_CUSTOM_LIFETIME_SPELLS (1613)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

控制卡牌是否应抑制自定义生命周期法术特效（custom lifetime spells——随从在场期间持续存在的视觉效果法术，如光环动画、持续特效等）。当 GameEntity、当前玩家控制器（Controller）或实体本身拥有此 tag 时，卡牌不会播放这些自定义视觉效果。

`Card.cs` 的 `WillSuppressCustomLifetimeSpells()` 方法在三个层级独立检查此 tag：首先检查当局 GameEntity，其次检查当前卡牌的控制器，最后检查卡牌实体自身。任一层级满足即返回 true，抑制自定义生命周期法术。三个检查层级相互独立（通过 `||` 连接），各自独立判断。

该方法与两个平行的抑制方法结构一致且相互独立：`WillSuppressCustomSummonSpells()`（检查 FORCE_NO_CUSTOM_SUMMON_SPELLS，抑制召唤入场特效）和 `WillSuppressCustomKeywordSpells()`（检查 FORCE_NO_CUSTOM_KEYWORD_SPELLS，抑制关键词相关特效）。三者各自独立判断、独立返回值，组成一个强制抑制法术特效的 tag 系列，分别作用于召唤特效、生命周期特效和关键词特效三种不同的法术类型。

### 值的来源

此 tag 无 dbf 记录。推测由服务端在特定游戏模式或场景下运行时设置，或作为 aura 效果动态应用。写入方未在客户端代码中。

### 生命周期

推测在对局中由服务端动态控制。客户端仅读取，不修改。

## 代码引用

### Card.cs — `WillSuppressCustomLifetimeSpells()`（行：1044-1048）

```csharp
public bool WillSuppressCustomLifetimeSpells()
{
    GameState gameState = GameState.Get();
    return (gameState != null && gameState.GetGameEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_LIFETIME_SPELLS))
        || this.GetController().HasTag(GAME_TAG.FORCE_NO_CUSTOM_LIFETIME_SPELLS)
        || this.GetEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_LIFETIME_SPELLS);
}
```

三层级检查：GameEntity → Controller → Entity。任一满足即抑制自定义生命周期法术特效。

### GAME_TAG.cs — 枚举定义（行：1485）

```csharp
FORCE_NO_CUSTOM_LIFETIME_SPELLS = 1613,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORCE_NO_CUSTOM_SUMMON_SPELLS | 1614 | 同系列 FORCE_NO_CUSTOM_*_SPELLS tag，WillSuppressCustomSummonSpells() 中以相同三层级模式检查 |
| FORCE_NO_CUSTOM_KEYWORD_SPELLS | 1615 | 同上，WillSuppressCustomKeywordSpells() 中也用相同模式 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 抑制自定义生命周期法术特效 |
| 0 / 未设置 | 不抑制，正常播放生命周期法术 |

dbf 无记录——推测为纯运行时 tag。
