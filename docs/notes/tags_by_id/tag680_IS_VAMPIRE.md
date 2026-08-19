# IS_VAMPIRE (680)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

IS_VAMPIRE 是一个布尔型标记 tag，表示实体具有"吸血鬼"属性。客户端在两处消费此 tag：

1. **视觉特效**：Player.cs 的 OnTagChanged 中，当此 tag 在玩家 entity 上变化时，触发英雄卡牌上的 `SpellType.IS_VAMPIRE` 视觉特效，表现为吸血鬼主题的外观效果。

2. **钻石卡视觉效果抑制**：Actor.cs 的 `IsEntityStateBadForHeroDiamondVisuals()` 方法中，HasTag(IS_VAMPIRE) 会阻止英雄的钻石卡视觉特效激活——吸血鬼状态被视为与钻石卡视觉效果不兼容的状态之一（与冰冻、复生、潜行、休眠、激怒并列）。

### 值的来源

纯运行时 tag，服务端在实体获得/失去吸血鬼属性时设置。dbf 无记录。

### 生命周期

- **写入**：服务端在相关效果触发时设置/清除
- **读取**：OnTagChanged 视觉特效触发；Actor 视觉效果兼容性检查
- **对局中变化**：推测可被施加和移除（OnTagChanged 监听变化）

## 代码引用

### Player.cs — OnTagChanged 吸血鬼视觉特效（行：1244-1248）

```csharp
if (tag == GAME_TAG.IS_VAMPIRE)
{
    Card heroCard5 = this.GetHeroCard();
    this.ToggleActorSpellOnCard(heroCard5, change, SpellType.IS_VAMPIRE);
    return;
}
```

**消费方式**：OnTagChanged 中通过枚举值比较响应。切换英雄卡牌上的 IS_VAMPIRE 视觉特效。

### Actor.cs — 钻石卡视觉效果抑制（行：1626）

```csharp
bool flag = this.m_entity.HasTag(GAME_TAG.FROZEN);
bool flag2 = this.m_entity.HasTag(GAME_TAG.REBORN);
bool flag3 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag4 = this.m_entity.HasTag(GAME_TAG.DORMANT);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag6 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
// ...
return flag || flag2 || flag3 || flag4 || flag5 || flag7 || flag6;
```

**消费方式**：HasTag 存在性检查。IS_VAMPIRE 是阻止钻石卡英雄视觉效果激活的 7 个条件之一。返回值用于 `IsEntityStateBadForHeroDiamondVisuals()`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FROZEN | — | 同为 Actor.cs 中阻止钻石卡视觉效果的条件，并列检查 |
| DORMANT | — | 同上，并列 HasTag 检查 |
| STEALTH | — | 同上 |

## 值语义

**类型**：布尔型标记

| 值 | 含义 |
|----|------|
| 0（无 tag） | 非吸血鬼状态（默认） |
| 1（有 tag） | 吸血鬼状态——触发视觉特效 + 抑制钻石卡视觉效果 |

dbf 无记录——纯运行时 tag。
