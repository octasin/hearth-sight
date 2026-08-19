# PET_VARIANT_ID (4037)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 5 files, 8 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag, SetTag）

## 机制

在酒馆战棋对局中记录当前对手的**宠物皮肤变体 ID**（Pet Variant ID）。此 tag 存储在对手（opposing player）的 Player 实体上，用于加载和显示对手使用的宠物外观。

此 tag 的完整生命周期：
- **写入**（SetTag）：在 `PetGameplayManager.UpdateBaconCombatOpponent()` 中，当战斗对手切换时，从对手的 `PetControllerGame.PetVariantId` 读取宠物变体 ID 并写入对手 Player 实体的此 tag。
- **读取**：`BaconBoard` 读取此 tag 获取 `PetVariantDbfRecord`，用于在棋盘角落加载对应宠物皮肤的可替换装饰（如底部左侧的宠物角标）。
- **读取**：`PetControllerBoard` 用于宠物显示板的管理。
- **读取**：`CornerSpellReplacementManager` 用于控制与宠物关联的法术替换效果。
- **Tag 变化响应**：在 `Player.OnTagChanged()` 中，此 tag 的变化触发 `GameState.UpdateCornerReplacements()` 刷新棋盘角落装饰。

旧对手离开时此 tag 被设为 0（并销毁旧宠物对象），新对手进入时设为新对手的 PetVariantId。

值的来源：此 tag 在客户端代码中有写入（SetTag），写入方为 `PetGameplayManager`。数据来源为 `PetControllerGame.PetVariantId`。

### 生命周期

对局中随战斗对手切换而动态变化。每次进入新的战斗回合时，客户端从 `PetGameplayManager` 读取当前对手的宠物 ID 并写入此 tag。旧值被覆盖。

## 代码引用

### PetGameplayManager.cs — `UpdateBaconCombatOpponent()`（行：159-170）

```csharp
PetControllerGame petControllerGame;
if (this.TryGetPet(this.m_currentBaconOpponentPlayerId, out petControllerGame))
{
	opposingPlayer.SetTag(GAME_TAG.PET_VARIANT_ID, 0);
	if (petControllerGame != null)
	{
		petControllerGame.DestroyPetObject();
	}
}
this.m_currentBaconOpponentPlayerId = playerId;
PetControllerGame petControllerGame2;
if (this.TryGetPet(this.m_currentBaconOpponentPlayerId, out petControllerGame2))
{
	opposingPlayer.SetTag(GAME_TAG.PET_VARIANT_ID, petControllerGame2.PetVariantId);
```

主要写入点：旧对手 → 设为 0 并销毁宠物；新对手 → 设为对手的 `PetVariantId`。

### BaconBoard.cs — 加载宠物皮肤装饰（行：431）

```csharp
if (side == Player.Side.FRIENDLY)
{
	PetVariantDbfRecord record = GameDbf.PetVariant.GetRecord(localSidePlayer.GetTag(GAME_TAG.PET_VARIANT_ID));
	if (record != null)
	{
		BaconBoardSkinBehaviour baconBoardSkinBehaviour = isCombat ? this.m_FullBoardSkin.m_CombatInstance : this.m_FullBoardSkin.m_TavernInstance;
		CornerReplacementPetType petCornerType = (CornerReplacementPetType)(isCombat ? 0 : record.CornerId);
		baconBoardSkinBehaviour.ReplaceCornerForPet(CornerReplacementPosition.BOTTOM_LEFT, petCornerType);
	}
}
```

读取此 tag 获取 PetVariantDbfRecord，根据 `CornerId` 替换棋盘左下角的宠物角标装饰。

### Player.cs — `OnTagChanged()`（行：1409, 1417）

```csharp
else if (tag != GAME_TAG.PET_VARIANT_ID)
{
	// ...其他 tag 处理
}
GameState.Get().UpdateCornerReplacements();
```

当此 tag 值变化时，调用 `UpdateCornerReplacements()` 刷新棋盘角落的所有宠物相关装饰。

### CornerSpellReplacementManager.cs（行：36, 44）

读取此 tag 用于管理与宠物皮肤关联的法术替换视觉效果。

### PetControllerBoard.cs（行：318）

读取此 tag 用于宠物控制器面板的显示管理。

## 关联 tag

无明确关联 tag——此 tag 独立管理宠物皮肤 ID。

## 值语义

**类型**：数值（PetVariant 的 dbf 记录 ID）

| 值 | 含义 |
|----|------|
| 0 | 无宠物/未知——旧对手离开后被清空 |
| N (>0) | 对应 `PetVariantDbfRecord` 中的宠物变体 ID |

值由 `PetGameplayManager.UpdateBaconCombatOpponent()` 写入，数据来源为 `PetControllerGame.PetVariantId`。dbf 无直接配置此 tag 的记录（tag 值是间接引用 PetVariant 表）。
