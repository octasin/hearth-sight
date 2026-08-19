# COST_UNHOLY (2198)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 132 records (CARD_TAG 102 + SUBSET_RULE 28 + CARD_CHANGE 2) | `_query_card_tag.py` → 102 cards
> 🔵 客户端可验证

## 机制

COST_UNHOLY 存储死亡骑士（Death Knight）卡牌的邪恶符文（Unholy Rune）消耗数量。它是 DK 符文系统的三符文之一，与 COST_BLOOD（鲜血）、COST_FROST（冰霜）并列。

客户端消费与 COST_BLOOD 完全相同（三者总是在同一代码块中并列读取）：
1. **实体属性查询**：`EntityBase.GetUnholyCost()` 封装了 `GetTag(COST_UNHOLY)`
2. **符文模式结构**：`RunePattern` 结构体读取 COST_UNHOLY 填充其 `Unholy` 字段
3. **序章识别**：RLK_Prologue_Fight_002 通过三个符文消耗之和 >0 判断 DK 卡牌

## 代码引用

### EntityBase.cs -- `GetUnholyCost()` (行: 842)

```csharp
	public int GetUnholyCost()
	{
		return this.GetTag(GAME_TAG.COST_UNHOLY);
	}
```

便利方法 -- 封装对 COST_UNHOLY tag 的读取。紧邻 `GetBloodCost()` 和 `GetFrostCost()`。

### RLK_Prologue_Fight_002.cs -- DK 卡牌检测 (行: 120)

```csharp
		int tag = entity.GetTag(GAME_TAG.COST_BLOOD);
		int tag2 = entity.GetTag(GAME_TAG.COST_UNHOLY);
		int tag3 = entity.GetTag(GAME_TAG.COST_FROST);
		if (tag + tag2 + tag3 > 0)
		{
			card = card2;
			break;
		}
```

DK 序章战斗：通过三个符文消耗之和 >0 识别 DK 卡牌。

### RunePattern.cs -- 构造函数 (行: 103)

```csharp
	this.Blood = entityBase.GetTag(GAME_TAG.COST_BLOOD);
	this.Frost = entityBase.GetTag(GAME_TAG.COST_FROST);
	this.Unholy = entityBase.GetTag(GAME_TAG.COST_UNHOLY);
```

`RunePattern` 从实体读取三个符文消耗填充对应字段。

### RunePattern.cs -- `SetCostsFromEntity()` (行: 129)

```csharp
	this.Blood = entityBase.GetTag(GAME_TAG.COST_BLOOD);
	this.Frost = entityBase.GetTag(GAME_TAG.COST_FROST);
	this.Unholy = entityBase.GetTag(GAME_TAG.COST_UNHOLY);
```

同构造函数逻辑，提供外部调用的成本设置方法。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COST_BLOOD | 2196 | 同为 DK 符文消耗 -- 鲜血符文，与 COST_UNHOLY 并列使用 |
| COST_FROST | 2197 | 同为 DK 符文消耗 -- 冰霜符文，与 COST_UNHOLY 并列使用 |

三者总是在一起被读取 -- `RunePattern` 和 `RLK_Prologue_Fight_002` 均同时读取三个 tag。

## 值语义

**类型**：数值（int）-- 符文消耗数量

| 值 | 含义 |
|----|------|
| 0 | 无邪恶符文消耗 |
| 1 | 需要 1 个邪恶符文 |
| 2 | 需要 2 个邪恶符文 |
| 3 | 需要 3 个邪恶符文 |

102 张卡牌在 CARD_TAG 中设置了此 tag：71 张值=1，27 张值=2，4 张值=3。SUBSET_RULE 中有 28 条记录使用此 tag 进行子集规则匹配，CARD_CHANGE 中有 2 条记录。

## dbf

- **CARD_TAG**: 102 条记录（值分布：1→71, 2→27, 3→4）
- **SUBSET_RULE**: 28 条记录（使用 m_minValue/m_maxValue 进行符文消耗范围匹配）
- **CARD_CHANGE**: 2 条记录

tag 值在 dbf 中为静态配置，由卡牌设计时确定，推测对局中不变（客户端仅有 GetTag 读操作，无 SetTag 写操作）。
