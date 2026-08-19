# CORPSE_SPENDER (4058)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 77 records (CARD_TAG) | `_query_card_tag.py` → 77 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记一个实体为"尸体消耗者"（Corpse Spender）——即死亡骑士（Death Knight）职业中使用尸体资源的实体。此 tag 在 `CorpseCounter` 中决定是否显示尸体计数器 UI。

在 `IsDeathKnightEntity()` 判断中：拥有此 tag 的任意实体，或拥有 `DEATHKNIGHT` 职业标签的单一职业实体，都被视为"死亡骑士实体"。当玩家拥有任何死亡骑士实体（英雄或挂件/附魔）时，尸体计数器 UI 显示。

此 tag 解决了混合职业卡牌的问题：一张多职业卡牌如果具有 `DEATHKNIGHT` 类但不一定是纯粹 DK 卡，通过此 tag 可以精确标记哪些实体需要尸体计数器。

77 张卡牌在 dbf 中配置了此 tag。

值的来源：卡牌数据静态配置（CARD_TAG）。

### 生命周期

实体创建时从 dbf 加载。对局中通常不变。

## 代码引用

### CorpseCounter.cs — `IsDeathKnightEntity()`（行：169-171）

```csharp
private bool IsDeathKnightEntity(Entity entity)
{
	return entity != null && (entity.HasTag(GAME_TAG.CORPSE_SPENDER) || 
		(entity.HasClass(TAG_CLASS.DEATHKNIGHT) && !entity.IsMultiClass()));
}
```

判定条件：拥有 CORPSE_SPENDER tag，或为纯 DK 职业（非多职业）。任一满足即为 DK 实体。

### CorpseCounter.cs — `ShouldShowCorpseCounter()`（行：186-192）

```csharp
if (this.IsDeathKnightEntity(player.GetHero()))
{
	return true;
}
foreach (Entity entity in player.GetAttachments())
{
	if (entity != null && entity.HasTag(GAME_TAG.CORPSE_SPENDER))
	{
		return true;
	}
}
```

显示尸体计数器的两个条件：英雄是 DK 实体，或任意挂件（附魔等）拥有此 tag。

## 关联 tag

无明确关联 tag。

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 1（存在） | 实体消耗尸体资源，触发尸体计数器 UI 显示 |
| 不存在 | 不影响尸体计数器显示 |

dbf 记录：77 张卡牌。所有值均为 1。
