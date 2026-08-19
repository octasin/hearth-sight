# LETTUCE_IS_EQUPIMENT (1855)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 1418 records (CARD_TAG.json) | `_query_card_tag.py` → 1418 cards

## 机制

标记一个佣兵战纪技能实体为"装备"（Equipment）类型。佣兵战纪中每个佣兵同时拥有技能（Ability）和装备——装备是佣兵可装备的被动效果，在战斗中提供额外属性或特效。此 tag 在 `IsLettuceAbility()` 返回 true 的基础上进一步区分：技能 + 有此 tag = 装备；技能 + 无此 tag = 主动技能。

客户端仅在 EntityBase.cs 的 `IsLettuceEquipment()` 方法中使用此 tag。这是一个复合判断：实体必须同时是佣兵技能（`IsLettuceAbility()`）且拥有此 tag 才算装备。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 1418 条记录，覆盖所有佣兵装备实体。

### 生命周期

对局和收藏界面中，客户端按需读取以区分钟类。对局中不变——由 dbf 静态配置。

## 代码引用

### EntityBase.cs — `IsLettuceEquipment()`（行：380-383）

```csharp
public bool IsLettuceEquipment()
{
    return this.IsLettuceAbility() && this.HasTag(GAME_TAG.LETTUCE_IS_EQUPIMENT);
}
```

复合判断逻辑：先通过 `IsLettuceAbility()` 确认实体是佣兵技能，再通过此 tag 进一步确认属于装备子类型。两个条件缺一不可。

### GAME_TAG.cs — 枚举定义（行：~2068 附近）

```csharp
LETTUCE_IS_EQUPIMENT = 1855,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_EQUIPMENT_ID | 1856 | 补充：装备实体的具体装备 ID——IsLettuceEquipment() 判断类型，LETTUCE_EQUIPMENT_ID 提供具体装备数据 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 佣兵主动技能——非装备 |
| 1 | 佣兵装备——实体的技能类型为装备 |

### dbf 记录摘要

- **CARD_TAG.json**：1418 条记录
- 全部值为 1（布尔标记）
