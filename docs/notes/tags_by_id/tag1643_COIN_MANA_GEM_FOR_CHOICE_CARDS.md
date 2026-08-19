# COIN_MANA_GEM_FOR_CHOICE_CARDS (1643)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

控制"发现"类卡牌（choice cards）是否使用硬币法力水晶样式（coin mana gem）的视觉展示。

`Actor.cs` 的 `UseCoinManaGemForChoiceCard()` 方法检查当前 GameEntity 是否拥有此 tag。若拥有且满足以下条件之一，则返回 true（使用硬币水晶样式）：
- 不在酒馆战棋模式中；或
- 实体不是任务（quest）类型；或
- 实体拥有 BACON_SHOW_COST_ON_DISCOVER tag

在酒馆战棋模式中且实体为任务类型时，需要额外的 BACON_SHOW_COST_ON_DISCOVER tag 才使用硬币水晶——否则任务类发现卡牌不会显示法力水晶。

### 值的来源

此 tag 无 dbf 记录。推测由服务端在对局初始化时设置在 GameEntity 上。写入方未在客户端代码中。

### 生命周期

推测在当局 GameEntity 初始化时设置，对局中不变。客户端仅读取 GameEntity 上的此 tag。

## 代码引用

### Actor.cs — `UseCoinManaGemForChoiceCard()`（行：6648-6652）

```csharp
public bool UseCoinManaGemForChoiceCard()
{
    GameEntity gameEntityIfAllowed = this.GetGameEntityIfAllowed();
    return gameEntityIfAllowed != null
        && gameEntityIfAllowed.HasTag(GAME_TAG.COIN_MANA_GEM_FOR_CHOICE_CARDS)
        && (!GameMgr.Get().IsBattlegrounds()
            || this.m_entity == null
            || !this.m_entity.IsQuest()
            || this.m_entity.HasTag(GAME_TAG.BACON_SHOW_COST_ON_DISCOVER));
}
```

检查 GameEntity 上的 tag 决定是否对 choice card 使用硬币法力水晶样式。酒馆战棋任务有额外约束。

### GAME_TAG.cs — 枚举定义（行：1579）

```csharp
COIN_MANA_GEM_FOR_CHOICE_CARDS = 1643,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SHOW_COST_ON_DISCOVER | 1609 | 酒馆战棋中任务类 choice card 的额外条件——需要此 tag 才显示法力水晶 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 在满足条件时为 choice card 使用硬币法力水晶样式 |
| 0 / 未设置 | 不使用硬币法力水晶样式 |

dbf 无记录——推测为纯运行时 tag，设置在 GameEntity 上。
