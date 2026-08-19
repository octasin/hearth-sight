# BACON_NUM_FREE_REROLLS_USED (3904)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_NUM_FREE_REROLLS_USED 是酒馆战棋中记录玩家已使用的免费重选次数的数值型 tag。与 BACON_PREMIUM_FREE_REROLLS (3901) 配对：`PREMIUM - USED = 剩余免费重选次数`。

与 BACON_NUM_MULLIGAN_REFRESH_USED (3842) 类似的减法计数模式——但区别在于这是一个免费重选（premium free reroll）的计数器，而非普通的 mulligan refresh。

### 值的来源

推测由服务端在玩家使用免费重选后递增。dbf 无记录。

### 生命周期

客户端仅读取。推测值递增（每次免费重选 +1），不递减。

## 代码引用

### Entity.cs — `BaconFreeRerollLeft()`（行 3797-3805）

```csharp
public virtual int BaconFreeRerollLeft()
{
	global::Player controller = this.GetController();
	if (controller == null)
	{
		return 0;
	}
	return controller.GetTag(GAME_TAG.BACON_PREMIUM_FREE_REROLLS) - controller.GetTag(GAME_TAG.BACON_NUM_FREE_REROLLS_USED);
}
```

从控制器读取已使用次数和总次数，计算剩余。

### Player.cs — `BaconFreeRerollLeft()`（行 339）

```csharp
return base.GetTag(GAME_TAG.BACON_PREMIUM_FREE_REROLLS) - base.GetTag(GAME_TAG.BACON_NUM_FREE_REROLLS_USED);
```

Player 自身的剩余计算。

其余调用点（lines 1389, 1430）在重选逻辑中重复读取。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PREMIUM_FREE_REROLLS | 3901 | 配对使用——USED 从 PREMIUM 中扣除 |

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 未使用免费重选 |
| >0 | 已使用的免费重选次数 |

## dbf

无记录。值为运行时动态计数。
