# FALLBACK_ENCHANTMENT_PORTRAIT_DBID (3664)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 45 records (CARD_TAG.json) | `_query_card_tag.py` → 45 cards
> 🔵 客户端可验证（GetTag + HasTag 存在）

## 机制

此 tag 为附魔（Enchantment）卡牌指定"回退肖像"的创建者数据库 ID。在炉石传说中，附魔卡牌通常显示其"创建者"卡牌的肖像（例如，由某张法术卡牌创建的附魔会显示该法术的卡图作为肖像）。但当创建者卡牌本身没有附魔肖像（即 `HasEnchantmentPortrait` 返回 false）时，需要一个回退方案。

此 tag 的值为一个卡牌数据库 ID（DBID），指向一张"替身"卡牌——该卡牌的肖像是专门为此类附魔设计的。流程如下：

1. 客户端调用 `SetEnchantmentPortraitCardID(creatorDBID)` 设置附魔的肖像
2. 如果创建者 EntityDef 存在，先检查创建者卡牌自身是否有附魔肖像
3. 如果没有（`!HasEnchantmentPortrait`），检查创建者 EntityDef 是否携带此 tag
4. 如果有，读取此 tag 的值（回退 DBID），递归调用 `SetEnchantmentPortraitCardID(fallbackDBID)`——用回退卡牌的 ID 重新查询肖像

这个机制允许开发者为一类附魔设计统一的"通用附魔肖像"，而不需要为每张可能创建附魔的卡牌单独设置肖像。

### 值的来源

dbf 静态配置（`CARD_TAG` 表，45 条记录）。值为卡牌数据库 ID，指向用作回退肖像的卡牌。值范围较大（57110-130078），每个值对应一张特定的替身卡牌。

### 生命周期

对局中不变。在附魔实体创建时从 dbf 加载的 EntityDef 中读取。仅用于 UI 显示（肖像选择），不影响游戏逻辑。

## 代码引用

### Entity.cs — `SetEnchantmentPortraitCardID()`（行：1314, 1316）
```csharp
public void SetEnchantmentPortraitCardID(int creatorDBID)
{
	this.m_enchantmentCreatorCardIDForPortrait = null;
	EntityDef entityDef = DefLoader.Get().GetEntityDef(creatorDBID, true);
	if (entityDef == null)
	{
		return;
	}
	if (!this.HasEnchantmentPortrait(entityDef.GetCardId()) && entityDef.HasTag(GAME_TAG.FALLBACK_ENCHANTMENT_PORTRAIT_DBID))
	{
		this.SetEnchantmentPortraitCardID(entityDef.GetTag(GAME_TAG.FALLBACK_ENCHANTMENT_PORTRAIT_DBID));
		return;
	}
	this.m_enchantmentCreatorCardIDForPortrait = entityDef.GetCardId();
}
```

附魔肖像解析逻辑（行 1314-1319）：
- 通过 `creatorDBID` 获取创建者的 EntityDef
- 行 1314：双重条件——创建者卡牌没有附魔肖像 **且** 创建者 EntityDef 携带 `FALLBACK_ENCHANTMENT_PORTRAIT_DBID`
- 行 1316：满足条件时，读取 tag 值作为新的 DBID，递归调用 `SetEnchantmentPortraitCardID(fallbackDBID)` 尝试用回退卡牌解析肖像
- 不满足条件或回退卡牌有肖像：直接将创建者卡牌 ID 保存为肖像来源

行 1314 使用 `HasTag` 检查是否存在回退 DBID，行 1316 使用 `GetTag` 读取具体的回退卡牌 ID。

## 关联 tag

无直接关联的 GAME_TAG。此 tag 的消费模式独立——仅在附魔肖像解析的 fallback 路径中使用，与 `HasEnchantmentPortrait`（内部方法，非 tag）配合。

## 值语义

**类型**：数值（卡牌数据库 ID 引用）

| 值 | 含义 |
|----|------|
| 卡牌 DB ID | 指向用作回退肖像的替身卡牌 |
| 0 或未设置（HasTag 为 false） | 无回退肖像（使用创建者卡牌自身的肖像或默认肖像） |

dbf 中 45 条记录，值分布为不重复的卡牌 DB ID（如 63626 出现 13 次，122205 出现 3 次等）。不同附魔创建者可以指向同一个回退肖像卡牌。
