# LETTUCE_SELECTED_SUBCARD_INDEX (1661)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

存储佣兵战纪（Lettuce/Mercenaries）中佣兵技能当前选中的子卡牌（subcard）索引值。佣兵的技能可能有多个子卡牌（如"选择一项"效果），此 tag 记录当前激活的子卡牌序号。

`Card.cs` 的 `GetPreparedLettuceAbilitySpeedValue()` 方法在计算技能速度值时使用此 tag。当技能实体有 `HIDE_COST` tag 且拥有子卡牌时，读取主实体的 LETTUCE_SELECTED_SUBCARD_INDEX 值作为索引，从子卡牌 ID 列表中获取对应的子卡牌实体，然后读取该子卡牌的法力消耗作为技能速度值。

### 值的来源

此 tag 无 dbf 记录。推测由客户端 UI 交互逻辑动态设置——当玩家在技能子选项中选择时更新。写入方未在搜索范围内确认。

### 生命周期

推测在玩家选择技能的子选项时设置，选择变更时更新。对局中可能频繁变化。

## 代码引用

### Card.cs — `GetPreparedLettuceAbilitySpeedValue()`（行：5705-5719）

```csharp
public int GetPreparedLettuceAbilitySpeedValue()
{
    global::Entity preparedLettuceAbilityEntity = this.GetPreparedLettuceAbilityEntity();
    if (preparedLettuceAbilityEntity != null)
    {
        int cost = preparedLettuceAbilityEntity.GetCost();
        if (preparedLettuceAbilityEntity.HasTag(GAME_TAG.HIDE_COST)
            && preparedLettuceAbilityEntity.HasSubCards()
            && this.m_entity != null)
        {
            int tag = this.m_entity.GetTag(GAME_TAG.LETTUCE_SELECTED_SUBCARD_INDEX);
            List<int> subCardIDs = preparedLettuceAbilityEntity.GetSubCardIDs();
            if (subCardIDs.Count > tag)
            {
                global::Entity entity = GameState.Get().GetEntity(subCardIDs[tag]);
                if (entity != null)
                {
                    // 从子卡牌获取速度值
                }
            }
        }
    }
}
```

读取 LETTUCE_SELECTED_SUBCARD_INDEX 作为子卡牌列表索引，解析当前选中的子卡牌以获取技能速度值。

### GAME_TAG.cs — 枚举定义（行：2033）

```csharp
LETTUCE_SELECTED_SUBCARD_INDEX = 1661,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_COST | 1439 | GetPreparedLettuceAbilitySpeedValue() 中与 LETTUCE_SELECTED_SUBCARD_INDEX 配合——需同时满足 HIDE_COST + HasSubCards 条件才读取此 tag |

## 值语义

**类型**：数值（零基索引）

| 值 | 含义 |
|----|------|
| 0, 1, 2... | 当前选中的子卡牌在 subCardIDs 列表中的索引位置 |
| 0 / 未设置 | 默认子卡牌（索引 0） |

dbf 无记录——推测为客户端 UI 运行时设置。
