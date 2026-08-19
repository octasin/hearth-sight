# INSPIRE (403)

## 机制

激励——使用英雄技能后触发的能力关键字（keyword）。当玩家激活英雄技能后，所有带有 INSPIRE 标记的友方实体依次触发其激励效果。

INSPIRE 是"冠军的试炼"扩展（The Grand Tournament）的核心关键字。客户端通过 `HasInspire()` 查询并映射到 SpellType.INSPIRE 用于触发视觉特效。

### 触发时序

1. 玩家点击英雄技能（Hero Power）
2. 英雄技能效果结算
3. 场上所有带 INSPIRE 的友方实体按顺序触发激励效果
4. 每个激励实体执行各自的 Power 定义

激励只在英雄技能被实际使用时触发——通过"获得英雄技能"、被动效果等途径不触发 INSPIRE。每回合通常只能使用一次英雄技能。

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 31 条记录——全部为 `isPowerKeywordTag=1, tagValue=1`，表明 INSPIRE 是一个纯 power keyword tag。

### 生命周期

- 对局开始：从 dbf 中的 INSPIRE 值初始化
- 对局中：值不变（keyword 标记，不被 buff/debuff 修改）
- 英雄技能使用后：服务端检查场上实体 `HasTag(INSPIRE)` → 触发激励效果
- 客户端：HasInspire() 查询用于 SpellType 映射和视觉效果

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
INSPIRE = 403,
```

### EntityBase.cs — 查询激励标记
```csharp
public bool HasInspire()
{
    return this.HasTag(GAME_TAG.INSPIRE);
}
```

### EntityBase.cs — 激励法术类型映射
```csharp
if (this.HasInspire())
{
    return SpellType.INSPIRE;
}
```

### Entity.cs — 另一处 SpellType 映射
```csharp
if (base.HasInspire())
{
    return SpellType.INSPIRE;
}
```

### GLOBAL.txt — 游戏内关键字文本
```
GLOBAL_KEYWORD_INSPIRE	Inspire
GLOBAL_KEYWORD_INSPIRE_TEXT	Does something after you use your Hero Power.
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_TIMES_HERO_POWER_USED_THIS_GAME | 394 | 本局英雄技能使用次数——INSPIRE 触发次数的上限参考 |
| HERO_POWER | 116 | 英雄技能标记——INSPIRE 的触发来源实体 |
| LIFESTEAL | 359 | 另一个 keyword——在 EntityBase::get_KeywordSpellType() 中与 INSPIRE 并列判断 |
| OVERKILL | 380 | 另一个 keyword——同一 SpellType 映射链中的邻近判断 |

## 值语义

**类型**：布尔（power keyword tag）

| 值 | 含义 |
|----|------|
| 0 | 无激励能力 |
| 1 | 具有激励——英雄技能使用后触发效果 |

dbf 中 31 条记录，全部 `isPowerKeywordTag=1, tagValue=1`。GLOBAL.txt 中有关键字文本定义。

## 未确认汇总

无。INSPIRE 的查询端在 EntityBase.cs/Entity.cs 中有完整代码，GLOBAL.txt 中有文本定义。
