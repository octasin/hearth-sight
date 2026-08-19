# HERO_ARMOR_GIVEN_ADDITIONAL (2778)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

HERO_ARMOR_GIVEN_ADDITIONAL 存储英雄的额外护甲加成值。这是酒馆战棋（推测）中英雄护甲计算系统的一部分——英雄的实际护甲 = 基础护甲 + 此 tag 的值。

客户端在两处消费此 tag：

1. **Entity.GetArmorBonus()**：读取实体自身和其 controller 上的此 tag 值并求和。返回 `entity.GetTag(HERO_ARMOR_GIVEN_ADDITIONAL) + controller.GetTag(HERO_ARMOR_GIVEN_ADDITIONAL)`——模式与同文件中的 `GetAttackBonus()` 完全一致（实体值 + 玩家值的两级叠加）。

2. **Player.cs tag 变更路由**：当此 tag 变更时，被路由到更新逻辑（通过 `tag == HERO_ARMOR_GIVEN_ADDITIONAL` 精确匹配，goto IL_3E0）。

dbf 无记录——纯运行时 tag。写入方推测在服务端（对局中根据英雄能力/装备动态设置），客户端只读。

## 代码引用

### Entity.cs — GetArmorBonus（行: 2786-2796）

```csharp
		public int GetArmorBonus()
		{
			int tag = base.GetTag(GAME_TAG.HERO_ARMOR_GIVEN_ADDITIONAL);
			global::Player controllerForDamageOrHealingBonus = this.GetControllerForDamageOrHealingBonus();
			if (controllerForDamageOrHealingBonus == null)
			{
				return tag;
			}
			int tag2 = controllerForDamageOrHealingBonus.GetTag(GAME_TAG.HERO_ARMOR_GIVEN_ADDITIONAL);
			return tag + tag2;
		}
```

与 `GetAttackBonus()` 结构完全一致——实体级和玩家级 tag 值求和。controller 为 null 时直接返回实体值。

### Player.cs — tag 变更路由（行: 1695-1697）

```csharp
				else
				{
					if (tag == GAME_TAG.HERO_ARMOR_GIVEN_ADDITIONAL)
					{
						goto IL_3E0;
					}
					if (tag != GAME_TAG.STARSHIP_LAUNCH_COST_DISCOUNT)
					{
						return;
```

tag 变更路由中的精确匹配分支——当此 tag 变更时跳转到 IL_3E0 执行 UI 刷新。

### GAME_TAG.cs — 枚举定义（行: 501）

```csharp
		HERO_ARMOR_GIVEN_ADDITIONAL = 2778,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_ATTACK_GIVEN_ADDITIONAL | 2776 | Entity.cs 中相邻的同类方法 GetAttackBonus()——完全相同的实体级+玩家级值求和模式 |

## 值语义

**类型**：整数（护甲加成）

| 值 | 含义 |
|----|------|
| 0 | 无额外护甲加成 |
| N > 0 | 英雄获得 N 点额外护甲 |

写入方推测在服务端（对局中根据英雄/装备动态设置），客户端只读。
