# BACON_DIED_LAST_COMBAT (2483)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 2 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

酒馆战棋专用 tag。服务端在每次战斗结算后将此 tag 设为布尔标记（值为 1/0），打到在上一场战斗中死亡的友方随从实体上。

客户端不设置此 tag，只读取它以驱动 UI 高亮效果：当玩家将鼠标悬停在一张手牌（该手牌具有关联 tag **BACON_DIED_LAST_COMBAT_HINT (2780)**）上时，ZonePlay 遍历战场上所有友方随从，检查哪些拥有 2483，将它们临时切换到 `CARD_VALID_TARGET` 演员状态（视觉高亮），鼠标移开后切回 `CARD_IDLE`。

简言之：
- **2483 是数据标记**——标在随从身上，表示「这个随从在上一场战斗中死了」
- **2780 是触发开关**——标在手牌上，表示「这张牌的效果涉及'上一场战斗死亡的随从'」

两者配合实现 UI 高亮提示：玩家鼠标悬停在带 2780 的手牌上 → 带 2483 的场上随从亮起，告知玩家哪些是合法目标。

### 值的来源

服务端在战斗结算阶段设置。客户端反编译代码中未找到 `SetTag(BACON_DIED_LAST_COMBAT)` 的任何调用，确认为纯服务端下发。

### 生命周期

1. **设置**：每场酒馆战棋战斗结算后，服务端在死亡友方随从实体上设置 `BACON_DIED_LAST_COMBAT = 1`
2. **读取**：募集阶段（玩家操作时间），当玩家鼠标悬停带 2780 的手牌时，UI 代码读取 2483 决定高亮哪些随从
3. **清除**：下一场战斗开始前或新招募阶段开始时，服务端移除标记。（客户端反编译代码中未找到清除逻辑，推测服务端在下一轮开始时重置）

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1819）

```csharp
// Token: 0x04010D02 RID: 68866
BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT,
// Token: 0x04010D03 RID: 68867
BACON_DIED_LAST_COMBAT = 2483,
// Token: 0x04010D04 RID: 68868
BACON_GLOBAL_ANOMALY_DBID = 2897,
```

tag 枚举定义，显式赋值 ID 2483。

---

### ZonePlay.cs — `OnDiedLastCombatMousedOver()`（行：315-329）

```csharp
// Token: 0x0600605D RID: 24669 RVA: 0x003091F4 File Offset: 0x003073F4
public override void OnDiedLastCombatMousedOver()
{
	foreach (Card card in this.m_cards)
	{
		Actor actor = card.GetActor();
		if (!(actor == null))
		{
			Entity entity = actor.GetEntity();
			if (entity != null && entity.HasTag(GAME_TAG.BACON_DIED_LAST_COMBAT))
			{
				actor.SetActorState(ActorStateType.CARD_VALID_TARGET);
			}
		}
	}
}
```

当鼠标悬停触发时，遍历战场上所有随从。对每个拥有 `BACON_DIED_LAST_COMBAT` 的随从，将其演员状态设为 `CARD_VALID_TARGET`（视觉高亮：绿色边框/发光效果，表示「可被指向」）。

---

### ZonePlay.cs — `OnDiedLastCombatMousedOut()`（行：332-347）

```csharp
// Token: 0x0600605E RID: 24670 RVA: 0x00309270 File Offset: 0x00307470
public override void OnDiedLastCombatMousedOut()
{
	foreach (Card card in this.m_cards)
	{
		Actor actor = card.GetActor();
		if (!(actor == null))
		{
			Entity entity = actor.GetEntity();
			if (entity != null && entity.HasTag(GAME_TAG.BACON_DIED_LAST_COMBAT))
			{
				actor.SetActorState(ActorStateType.CARD_IDLE);
			}
		}
	}
}
```

鼠标移开后，将所有被高亮的随从恢复为 `CARD_IDLE`（正常状态）。

---

### Card.cs — `NotifyMousedOver()`（行：462-465）

```csharp
	if (this.m_entity.IsControlledByFriendlySidePlayer() && this.m_entity.HasTag(GAME_TAG.BACON_DIED_LAST_COMBAT_HINT))
	{
		ZoneMgr.Get().OnDiedLastCombatMousedOver();
	}
```

这是 2780 的消费端，但它是调用链的**入口**。当玩家鼠标悬停在手牌上的一张拥有 `BACON_DIED_LAST_COMBAT_HINT` (2780) 的牌时，调用 `ZoneMgr.OnDiedLastCombatMousedOver()`，该函数遍历所有友方 zone 并调用各 zone 的 override——其中 ZonePlay 的 override 读取 2483 来高亮随从。

注意：此处检查的是 **2780 而非 2483**，说明手牌上的 tag 是 HINT 版本。

---

### Card.cs — `NotifyMousedOut()`（行：586-589）

```csharp
	if (this.m_entity.IsControlledByFriendlySidePlayer() && this.m_entity.HasTag(GAME_TAG.BACON_DIED_LAST_COMBAT_HINT))
	{
		ZoneMgr.Get().OnDiedLastCombatMousedOut();
	}
```

与上面对称的鼠标移出处理。

---

### ZoneMgr.cs — `OnDiedLastCombatMousedOver()`（行：2729-2735）

```csharp
// Token: 0x06006019 RID: 24601 RVA: 0x00308374 File Offset: 0x00306574
public void OnDiedLastCombatMousedOver()
{
	foreach (Zone zone in this.FindZonesForSide(global::Player.Side.FRIENDLY))
	{
		zone.OnDiedLastCombatMousedOver();
	}
}
```

ZoneMgr 作为中间层，将事件广播到所有友方 zone（包括 ZonePlay、ZoneHand、ZoneWeapon 等）。Zone 基类定义的是空 virtual 方法（行 551-553），只有 ZonePlay 真正 override 并读取 2483。

---

### ZoneMgr.cs — `OnDiedLastCombatMousedOut()`（行：2738-2744）

```csharp
// Token: 0x0600601A RID: 24602 RVA: 0x003083C8 File Offset: 0x003065C8
public void OnDiedLastCombatMousedOut()
{
	foreach (Zone zone in this.FindZonesForSide(global::Player.Side.FRIENDLY))
	{
		zone.OnDiedLastCombatMousedOut();
	}
}
```

同上，广播鼠标移出事件。

---

### Zone.cs — 基类空实现（行：551-553、556-558）

```csharp
// Token: 0x06005E54 RID: 24148 RVA: 0x0007BD7B File Offset: 0x00079F7B
public virtual void OnDiedLastCombatMousedOver()
{
}

// Token: 0x06005E55 RID: 24149 RVA: 0x0007BD7B File Offset: 0x00079F7B
public virtual void OnDiedLastCombatMousedOut()
{
}
```

Zone 基类定义虚方法，不做任何事。只有 ZonePlay override 了它们（见上文），因为只有战场上的随从需要高亮。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_DIED_LAST_COMBAT_HINT | 2780 | **UI 触发器**。标在手牌实体上（值也是 1/0 布尔）。当玩家鼠标悬停带此 tag 的手牌时，ZoneMgr 广播 `OnDiedLastCombatMousedOver()`，ZonePlay 读取 2483 来决定高亮哪些场上随从。2483 是「数据」，2780 是「提示开关」。 |

## 值语义

- **类型**：布尔标记（`HasTag` 方式检查，非数值读取）
- **值域**：0（未死亡/无标记）或 1（上一场战斗中死亡）
- **所在实体**：友方随从实体（ZonePlay 中的 minion）
- **消费方式**：仅客户端 UI 层读取，决定是否高亮随从。实际游戏逻辑（如复活效果、buff 目标选择）由服务端直接使用此 tag 判定，不在客户端代码中体现
