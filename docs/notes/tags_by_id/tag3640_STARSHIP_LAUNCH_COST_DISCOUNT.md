# STARSHIP_LAUNCH_COST_DISCOUNT (3640)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

此 tag 存储玩家当前拥有的"星舰发射费用折扣"数值。在炉石传说的星舰机制中，发射星舰需要消耗法力水晶（默认费用为 `GDB_905` 卡牌定义的 COST 值）。某些卡牌效果可以为星舰发射提供费用减免，减免额度记录在此 tag 中。

客户端通过此 tag 计算实际发射费用：

- **费用计算**：`GameUtils.StarshipLaunchCost()` 读取此 tag，从星舰发射基础费用中减去折扣值，返回最终需支付的法力水晶数
- **UI 更新**：`Player.OnTagChange` 在三个不同位置监听此 tag 的变化——当折扣值改变时，触发发射台按钮更新、星舰 Actor 网格组件更新和发射台组件刷新

此 tag 的值来自服务端——由对局中的卡牌效果（power 脚本）设置。dbf 无静态记录，是纯运行时 tag。

### 值的来源

运行时由服务端 power 脚本设置。当玩家触发星舰发射费用减免效果（如某些卡牌的战吼或法术效果）时，服务端修改此 tag 的值。写入方未在客户端代码中。

### 生命周期

对局中可变——随星舰相关效果触发而增减。客户端通过 `OnTagChange` 监听变化并实时更新 UI。

## 代码引用

### 读取侧 — 费用计算

#### GameUtils.cs — `StarshipLaunchCost()`（行：3741）
```csharp
public static int StarshipLaunchCost(global::Player player)
{
	if (player == null)
	{
		return -1;
	}
	int tag = player.GetTag(GAME_TAG.STARSHIP_LAUNCH_COST_DISCOUNT);
	return GameUtils.GetCardTagValue(GameUtils.STARSHIP_LAUNCH_CARD_ID, GAME_TAG.COST) - tag;
}
```

星舰发射费用计算公式（行 3741-3742）：最终费用 = 基础 COST - 折扣。其中 `STARSHIP_LAUNCH_CARD_ID` 是常量 `"GDB_905"`（星舰发射选项卡牌），`COST` tag 是 48（法力消耗）。若玩家为 null 返回 -1（无有效费用）。

### 响应侧 — 折扣变化时的 UI 更新

#### Player.cs — OnTagChange 分支 1（行：1369）
```csharp
else if (tag != GAME_TAG.STARSHIP_LAUNCH_COST_DISCOUNT)
{
	if (tag != GAME_TAG.BACON_PREMIUM_FREE_REROLLS)
	{
		return;
	}
	goto IL_676;
}
else
{
	if (StarshipHUDManager.Get() != null)
	{
		StarshipHUDManager.Get().UpdateLaunchButton(this);
		return;
	}
}
```

折扣变化响应（行 1369-1382）：当 tag 匹配时，通知 `StarshipHUDManager` 更新发射按钮状态（显示新的法力消耗数值、是否可发射）。

#### Player.cs — OnTagChange 分支 2（行：1699）
```csharp
if (tag != GAME_TAG.STARSHIP_LAUNCH_COST_DISCOUNT)
{
	return;
}
foreach (Card card2 in this.GetBattlefieldZone().GetCards())
{
	if (card2.GetEntity().IsLaunchpad())
	{
		card2.GetActor().UpdateMeshComponents();
		card2.UpdateActorState(false);
		break;
	}
}
```

折扣变化响应（行 1699-1712）：遍历战场卡牌，找到发射台星舰（`IsLaunchpad()`），刷新网格组件和 Actor 状态。

#### Player.cs — OnTagChange 分支 3（行：1793）
```csharp
if (tag != GAME_TAG.STARSHIP_LAUNCH_COST_DISCOUNT)
{
	return;
}
foreach (Card card in this.GetBattlefieldZone().GetCards())
{
	if (card.GetEntity().IsLaunchpad())
	{
		card.GetActor().UpdateLaunchpadComponents();
		break;
	}
}
```

折扣变化响应（行 1793-1804）：同样遍历战场找到发射台，调用 `UpdateLaunchpadComponents()` 刷新发射台视觉特效。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COST | 48 | 费用计算中的基础值——发射费用 = COST - 折扣 |
| LAUNCHPAD | 3563 | 折扣变化时触发发射台 UI 更新，通过 `IsLaunchpad()` 定位目标卡牌 |

## 值语义

**类型**：数值（法力水晶减免量）

| 值 | 含义 |
|----|------|
| 0 | 无折扣（按基础费用发射） |
| N（正整数） | 星舰发射费用减免 N 点法力水晶 |

最终发射费用 = `COST(GDB_905) - STARSHIP_LAUNCH_COST_DISCOUNT`，最小不低于 0（推测，由服务端保证）。
