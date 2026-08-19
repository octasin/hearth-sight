# BACON_UNLOCK_MULLIGAN_HERO_ENABLED (3896)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_UNLOCK_MULLIGAN_HERO_ENABLED 是设置在 GameEntity 上的布尔型全局开关，控制酒馆战棋中是否允许玩家付费解锁被锁定的英雄。当此 tag 为真时，即使英雄被 BACON_LOCKED_MULLIGAN_HERO (3877) 锁定，重选按钮仍然可以显示（但状态为 FREE_UNLOCK，即需要付费解锁）。

在 Entity.ShouldShowHeroRerollButton() 中，条件是：英雄未锁定 OR (英雄被锁定 AND 解锁功能已启用)。此 tag 就是解锁功能已启用的判断依据。

### 值的来源

推测由服务端根据对局规则设置（可能在某些回合后或特殊模式下开启）。dbf 无记录。

### 生命周期

客户端仅读取。推测值在对局中可能变化（如达到特定回合后启用解锁功能）。

## 代码引用

### Entity.cs — `ShouldShowHeroRerollButton()`（行 3731-3741）

```csharp
public bool ShouldShowHeroRerollButton()
{
	global::Entity gameEntity = GameState.Get().GetGameEntity();
	if (gameEntity == null)
	{
		return false;
	}
	bool flag = !base.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO);
	bool flag2 = base.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO) && gameEntity.HasTag(GAME_TAG.BACON_UNLOCK_MULLIGAN_HERO_ENABLED);
	return flag || flag2;
}
```

从 GameEntity 读取此 tag。flag2 为真时：英雄被锁定但解锁功能已启用，重选按钮仍可显示（需付费）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_LOCKED_MULLIGAN_HERO | 3877 | 配对条件——锁定 + 解锁启用 = 允许付费解锁 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 解锁功能未启用——被锁英雄无法重选 |
| 1 | 解锁功能已启用——被锁英雄可付费解锁 |

## dbf

无记录。值为运行时由服务端动态设置。
