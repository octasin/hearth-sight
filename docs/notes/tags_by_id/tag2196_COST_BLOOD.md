# COST_BLOOD (2196)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 116 records (CARD_TAG 89 + SUBSET_RULE 27) | `_query_card_tag.py` → 89 cards
> 🔵 客户端可验证

## 机制

COST_BLOOD 存储死亡骑士（Death Knight）卡牌的血符文（Blood Rune）消耗数量。它是 DK 符文系统的三符文之一，与 COST_FROST（冰霜）、COST_UNHOLY（邪恶）并列。

客户端消费：
1. **实体属性查询**：`EntityBase.GetBloodCost()` 封装了 `GetTag(COST_BLOOD)`，供所有需要查询符文消耗的代码使用
2. **符文模式结构**：`RunePattern` 结构体在初始化时读取 COST_BLOOD 填充其 `Blood` 字段，用于符文条件匹配
3. **序章识别**：RLK_Prologue_Fight_002 通过检查三个符文消耗之和是否 >0 来判断卡牌是否为 DK 卡

## 代码引用

### EntityBase.cs -- `GetBloodCost()` (行: 830)

```csharp
	public int GetBloodCost()
	{
		return this.GetTag(GAME_TAG.COST_BLOOD);
	}
```

便利方法 -- 封装对 COST_BLOOD tag 的读取，供所有需要查询血符文消耗的代码使用。同文件紧邻定义了 `GetFrostCost()` (COST_FROST) 和 `GetUnholyCost()` (COST_UNHOLY)。

### RLK_Prologue_Fight_002.cs -- DK 卡牌检测 (行: 119)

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

在 DK 序章战斗中，通过检查三个符文消耗之和 >0 来识别 DK 卡牌（非 DK 卡符文消耗全为 0）。

### RunePattern.cs -- 构造函数 (行: 101)

```csharp
	this.Blood = entityBase.GetTag(GAME_TAG.COST_BLOOD);
	this.Frost = entityBase.GetTag(GAME_TAG.COST_FROST);
	this.Unholy = entityBase.GetTag(GAME_TAG.COST_UNHOLY);
```

`RunePattern` 是符文模式结构体，从实体读取三个符文消耗填充对应字段。

### RunePattern.cs -- `SetCostsFromEntity()` (行: 127)

```csharp
	this.Blood = entityBase.GetTag(GAME_TAG.COST_BLOOD);
	this.Frost = entityBase.GetTag(GAME_TAG.COST_FROST);
	this.Unholy = entityBase.GetTag(GAME_TAG.COST_UNHOLY);
```

同 RunePattern 构造函数逻辑，提供外部调用的成本设置方法。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COST_FROST | 2197 | 同为 DK 符文消耗 -- 冰霜符文，与 COST_BLOOD 并列使用 |
| COST_UNHOLY | 2198 | 同为 DK 符文消耗 -- 邪恶符文，与 COST_BLOOD 并列使用 |

三者总是在一起被读取 -- `RunePattern` 和 `RLK_Prologue_Fight_002` 均同时读取三个 tag。

## 值语义

**类型**：数值（int）-- 符文消耗数量

| 值 | 含义 |
|----|------|
| 0 | 无血符文消耗 |
| 1 | 需要 1 个血符文 |
| 2 | 需要 2 个血符文 |
| 3 | 需要 3 个血符文 |

89 张卡牌在 CARD_TAG 中设置了此 tag：58 张值=1，25 张值=2，6 张值=3。SUBSET_RULE 中有 27 条记录使用此 tag 进行子集规则匹配。

## dbf

- **CARD_TAG**: 89 条记录（值分布：1→58, 2→25, 3→6）
- **SUBSET_RULE**: 27 条记录（使用 m_minValue/m_maxValue 进行符文消耗范围匹配，如 m_minValue=2, m_maxValue=2 匹配 2 血符文消耗的卡牌）

tag 值在 dbf 中为静态配置，由卡牌设计时确定，推测对局中不变（客户端仅有 GetTag 读操作，无 SetTag 写操作）。
