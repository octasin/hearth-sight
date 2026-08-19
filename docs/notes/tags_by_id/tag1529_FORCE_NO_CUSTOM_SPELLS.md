# FORCE_NO_CUSTOM_SPELLS (1529)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 强制禁用卡牌的自定义法术特效。客户端在 `Card.WillSuppressCustomSpells()` 中三层检查：GameEntity、控制器（Player）、实体自身——任一有该 tag 即返回 true，抑制该卡牌的所有自定义法术视觉。这是一个覆盖级开关，即使在卡牌设计时配置了自定义特效，此 tag 也能强制禁用。

代码中还有两个结构完全相同的配套 tag：`FORCE_NO_CUSTOM_SUMMON_SPELLS`（抑制自定义召唤特效）和 `FORCE_NO_CUSTOM_LIFETIME_SPELLS`（抑制自定义持续特效）。三者共同构成自定义法术特效的三级抑制体系。

写入方未在客户端代码中暴露，三层检查暗示写入方可灵活选择作用域（全局模式→单个玩家→单个实体）。dbf 无静态配置记录。

## 代码引用

### Card.cs — `WillSuppressCustomSpells()`（行：1030-1034）

```csharp
public bool WillSuppressCustomSpells()
{
    GameState gameState = GameState.Get();
    return (gameState != null && gameState.GetGameEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SPELLS)) || this.GetController().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SPELLS) || this.GetEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SPELLS);
}
```

三层回退检查：GameEntity（全局）→ Controller（玩家）→ Entity（实体自身）。任一满足即抑制全部自定义法术特效。

### Card.cs — `WillSuppressCustomSummonSpells()` 和 `WillSuppressCustomLifetimeSpells()`（行：1037-1047）

```csharp
public bool WillSuppressCustomSummonSpells()
{
    GameState gameState = GameState.Get();
    return (gameState != null && gameState.GetGameEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SUMMON_SPELLS)) || this.GetController().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SUMMON_SPELLS) || this.GetEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_SUMMON_SPELLS);
}

public bool WillSuppressCustomLifetimeSpells()
{
    GameState gameState = GameState.Get();
    return (gameState != null && gameState.GetGameEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_LIFETIME_SPELLS)) || this.GetController().HasTag(GAME_TAG.FORCE_NO_CUSTOM_LIFETIME_SPELLS) || this.GetEntity().HasTag(GAME_TAG.FORCE_NO_CUSTOM_LIFETIME_SPELLS);
}
```

配套方法展示了相同的三层检查模式，分别针对召唤特效和持续特效。三者结构完全一致。

### GAME_TAG.cs — 枚举定义（行：1481）

```csharp
FORCE_NO_CUSTOM_SPELLS = 1529,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORCE_NO_CUSTOM_SUMMON_SPELLS | -- | 同文件同模式——三层检查抑制自定义召唤特效 |
| FORCE_NO_CUSTOM_LIFETIME_SPELLS | -- | 同文件同模式——三层检查抑制自定义持续特效 |

注：三层检查用 `||` 连接——结果完全相同，仅作用域不同（全局→玩家→实体）。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不强制禁用，自定义特效按卡牌配置正常播放 |
| 1 | 强制禁用自定义法术特效 |

dbf 无记录——纯运行时 tag。可设置在 GameEntity / Player / Entity 三个层级，逐层回退检查。推测由服务端根据对局场景（如需要简化视觉效果时）设置。
