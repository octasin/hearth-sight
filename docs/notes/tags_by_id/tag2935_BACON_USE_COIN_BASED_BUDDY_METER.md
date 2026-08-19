# BACON_USE_COIN_BASED_BUDDY_METER (2935)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_USE_COIN_BASED_BUDDY_METER 标记当前酒馆战棋对局是否使用基于铸币消耗量的伙伴计量器（buddy meter）。该 tag 存储在 GameEntity 上，用于区分两种伙伴获取机制：传统版本（基于回合数）vs 新版本（基于花费铸币数）。

在 `EntityBase.IsCoinBasedHeroBuddy()` 中，该 tag 与 `IsBattlegroundHeroBuddy()` 组合判断：只有当实体是酒馆战棋英雄伙伴且 GameEntity 的 BACON_USE_COIN_BASED_BUDDY_METER tag 值不为 0 时，才判定为"基于铸币的伙伴"。`IsCoinBasedHeroBuddy()` 又被 `IsCardButton()` 方法调用——基于铸币的伙伴会被识别为"卡牌按钮"类型，影响 UI 渲染和交互行为。

dbf 中无此 tag 的记录，值为运行时由服务端在对局初始化时写入 GameEntity。

### 值的来源

推测由服务端在对局创建时根据对局规则版本写入 GameEntity。写入方未在客户端代码中。

### 生命周期

对局开始时写入，对局中不变化。在判断伙伴类型时被读取（`IsCoinBasedHeroBuddy()`），用于区分伙伴获取机制并影响 UI 渲染。

## 代码引用

### EntityBase.cs — `IsCoinBasedHeroBuddy()`（行：505-509）

```csharp
public bool IsCoinBasedHeroBuddy()
{
	GameState gameState = GameState.Get();
	GameEntity gameEntity = (gameState != null) ? gameState.GetGameEntity() : null;
	return this.IsBattlegroundHeroBuddy() && gameEntity != null && gameEntity.GetTag(GAME_TAG.BACON_USE_COIN_BASED_BUDDY_METER) != 0;
}
```

**消费代码**：三个条件同时满足才返回 true：(1) 是酒馆战棋英雄伙伴，(2) GameEntity 存在，(3) GameEntity 的此 tag 值不等于 0。防御性 null 检查覆盖了 GameState 和 GameEntity 为空的边界情况。

此方法被 `IsCardButton()`（行 513-515）调用：

```csharp
public bool IsCardButton()
{
	return this.IsHeroPower() || this.IsLocation() || this.IsGameModeButton() || this.IsLettuceAbility() || this.IsCoinBasedHeroBuddy();
}
```

基于铸币的伙伴被视为一种卡牌按钮类型，与英雄技能、地标、游戏模式按钮等并列。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BUDDY | 2154 | `IsBattlegroundHeroBuddy()` 判定实体为伙伴——BACON_USE_COIN_BASED_BUDDY_METER 在此基础上区分伙伴计量器类型 |

## 值语义

**类型**：整数（用作布尔）

代码仅检查 `!= 0`，不对具体正数值做区分。推测值为 1 表示启用铸币计量器：

| 值 | 含义 |
|----|------|
| 0 | 传统伙伴计量器（基于回合数） |
| 1（推测） | 铸币伙伴计量器——伙伴获取进度基于花费的铸币数 |

