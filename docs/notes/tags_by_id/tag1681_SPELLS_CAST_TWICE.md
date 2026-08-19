# SPELLS_CAST_TWICE (1681)

> **Tier 1** 🟡 部分可见 | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

此 tag 是"法术施放两次"效果的视觉标记。当 tag 在 Player 实体上变化时，客户端通过 `ToggleActorSpellOnCard` 在英雄卡牌上播放 `SPELLS_CAST_TWICE` 法术特效——这是一个纯视觉反馈，提示玩家当前英雄拥有"法术施放两次"的强化效果。

此 tag 本身不驱动法术是否真的施放两次——实际的法术翻倍逻辑由服务端处理。客户端消费代码仅为视觉特效的开关。

## 代码引用

### Player.cs — OnTagChanged 处理链（行：1308-1319）
```csharp
else if (tag <= GAME_TAG.SPELLS_CAST_TWICE)
{
    if (tag != GAME_TAG.DECK_POWER_UP)
    {
        if (tag != GAME_TAG.SPELLS_CAST_TWICE)
        {
            return;
        }
        Card heroCard7 = this.GetHeroCard();
        this.ToggleActorSpellOnCard(heroCard7, change, SpellType.SPELLS_CAST_TWICE);
        return;
    }
    else
    {
        Card heroCard8 = this.GetHeroCard();
        ...
```

在 Player 的 OnTagChanged 链中，`SPELLS_CAST_TWICE` 被匹配后调用 `ToggleActorSpellOnCard`——在英雄卡牌的 Actor 上切换 `SPELLS_CAST_TWICE` 类型的法术特效。tag 变化时自动切换对应的视觉状态（激活/取消）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DECK_POWER_UP | 1680 | 同属 OnTagChanged 链中 SPELLS_CAST_TWICE 的相邻处理分支——两者的值域条件 `tag <= GAME_TAG.SPELLS_CAST_TWICE` 共享 |

## 值语义

**类型**：推测为布尔。0 = 无"法术施放两次"效果，1 = 拥有"法术施放两次"效果。客户端代码仅检查 tag 匹配（`!=` 判断），不读取具体值——用于驱动视觉特效开关。
