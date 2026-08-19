# BACON_PREMIUM_FREE_REROLLS (3901)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 5 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_PREMIUM_FREE_REROLLS 是酒馆战棋中记录玩家拥有的免费重选总次数的数值型 tag。设置于 Player 实体上，与 BACON_NUM_FREE_REROLLS_USED (3904) 配对使用：`PREMIUM_FREE_REROLLS - NUM_FREE_REROLLS_USED = 剩余免费重选次数`。

在 Entity.BaconFreeRerollLeft() 和 Player 的相同方法中，客户端从控制器读取这两个 tag 并计算剩余次数。剩余次数 > 0 时，重选按钮显示为 FREE 状态。

### 值的来源

推测由服务端根据玩家等级/通行证状态设置。dbf 无记录。

### 生命周期

客户端仅读取。推测值为静态上限（对局中不变），已使用次数递增直到达到此上限。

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

从控制器 Player 实体读取免费重选总数和已使用数，计算剩余免费次数。

### Player.cs — `BaconFreeRerollLeft()`（行 339）

```csharp
return base.GetTag(GAME_TAG.BACON_PREMIUM_FREE_REROLLS) - base.GetTag(GAME_TAG.BACON_NUM_FREE_REROLLS_USED);
```

Player 自身的免费重选剩余计算——从 Player 实体（自身）读取两个 tag。

其余调用点（lines 1353, 1371, 1429）在相关重选逻辑中重复读取。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_NUM_FREE_REROLLS_USED | 3904 | 配对使用——PREMIUM - USED = 剩余免费次数 |

## 值语义

**类型**：数值（上限）

| 值 | 含义 |
|----|------|
| 0 | 无免费重选 |
| >0 | 可用的免费重选总次数 |

## dbf

无记录。值为运行时由服务端配置。
