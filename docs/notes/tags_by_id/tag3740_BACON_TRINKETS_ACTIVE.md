# BACON_TRINKETS_ACTIVE (3740)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

BACON_TRINKETS_ACTIVE 是酒馆战棋中控制饰品系统是否启用的布尔型 tag。它设置在 GameEntity 上，作为全局开关决定本局是否启用酒馆饰品机制。

客户端在两个位置读取：

1. **GameState.BattlegroundsAllowTrinkets()**：判断饰品系统是否允许——要求 GameEntity 上此 tag 非零且本地配置 `m_battlegroundsAllowTrinkets` 也为真。这是一个双重条件：tag 控制对局级开关，本地配置控制客户端级开关。
2. **MulliganManager.IsBaconTrinketActive()**：在换牌阶段检查饰品是否激活，用于控制换牌界面的饰品相关 UI 逻辑。

此 tag 与 BACON_QUESTS_ACTIVE 结构完全一致——两者都是 GameEntity 级全局开关，在相邻代码中被类似地查询。

值的写入方未在客户端代码中——推测由服务端在创建 GameEntity 时根据对局规则设置。

### 值的来源

推测由服务端在对局创建时写入 GameEntity。dbf 中仅有 1 条 CARD_TAG 记录（cardId 118669，值 1）。其余对局中此值由服务端动态控制。

### 生命周期

客户端仅读取（GetTag/HasTag），不写入。推测值在对局开始后不变——它是该对局的全局配置。

## 代码引用

### GameState.cs — `BattlegroundsAllowTrinkets()`（行 172-176）

```csharp
public bool BattlegroundsAllowTrinkets()
{
	bool flag = this.m_gameEntity == null || this.m_gameEntity.GetTag(GAME_TAG.BACON_TRINKETS_ACTIVE) != 0;
	return this.m_battlegroundsAllowTrinkets && flag;
}
```

双重检查：GameEntity 上的 tag 值（运行时对局状态）+ 本地配置 `m_battlegroundsAllowTrinkets`（客户端设置）。GameEntity 为空时默认允许（flag 为 true）。此方法紧邻 `BattlegroundsAllowQuests()`，后者以同样模式查询 BACON_QUESTS_ACTIVE。

### MulliganManager.cs — `IsBaconTrinketActive()`（行 3981-3984）

```csharp
private bool IsBaconTrinketActive()
{
	return GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_TRINKETS_ACTIVE);
}
```

在 MulliganManager 中查询 GameEntity 的 BACON_TRINKETS_ACTIVE tag。此方法与 `IsBaconQuestsActive()` 结构完全相同——两者都在 MulliganManager 中用于控制换牌阶段的特殊 UI 元素。附近还有 `IsBaconTimewarpActive()` 查询 BACON_ALT_TAVERN_SYSTEM_ACTIVE。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_QUESTS_ACTIVE | 2468 | 结构完全相同——同是 GameEntity 上的全局开关，代码中对称出现（GameState 相邻方法、MulliganManager 相邻方法） |
| BACON_ALT_TAVERN_SYSTEM_ACTIVE | 4519 | 同模式——在 MulliganManager 中与 BACON_TRINKETS_ACTIVE 并列的另一个全局开关 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 本局不启用饰品系统 |
| 非0 | 本局启用饰品系统 |

## dbf

CARD_TAG.json 中仅有 1 条记录：cardId 118669，值 1。无其他 dbf 来源。非 isReferenceTag、非 isPowerKeywordTag。此卡牌可能是用于测试或默认 GameEntity 的配置——对局中此 tag 的实际值由服务端动态设置。
