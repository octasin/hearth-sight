# HERO_ATTACK_GIVEN_ADDITIONAL (2776)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

HERO_ATTACK_GIVEN_ADDITIONAL 存储英雄的额外攻击力加成值。这是酒馆战棋（推测）中英雄攻击力计算系统的一部分——英雄的实际攻击力 = 基础攻击 + 此 tag 的值。

客户端在两处消费此 tag：

1. **Entity.GetAttackBonus()**：读取实体自身和其 controller 上的此 tag 值并求和。返回 `entity.GetTag(HERO_ATTACK_GIVEN_ADDITIONAL) + controller.GetTag(HERO_ATTACK_GIVEN_ADDITIONAL)`——实体自身值和玩家级值叠加。

2. **Player.cs tag 变更路由**：当此 tag 变更时，被路由到更新逻辑（通过 `tag <= HERO_ATTACK_GIVEN_ADDITIONAL` 分支，goto IL_3E0）。

dbf 无记录——纯运行时 tag。写入方推测在服务端（对局中根据英雄能力/装备动态设置），客户端只读。

## 代码引用

### Entity.cs — GetAttackBonus（行: 2773-2783）

```csharp
		public int GetAttackBonus()
		{
			int tag = base.GetTag(GAME_TAG.HERO_ATTACK_GIVEN_ADDITIONAL);
			global::Player controllerForDamageOrHealingBonus = this.GetControllerForDamageOrHealingBonus();
			if (controllerForDamageOrHealingBonus == null)
			{
				return tag;
			}
			int tag2 = controllerForDamageOrHealingBonus.GetTag(GAME_TAG.HERO_ATTACK_GIVEN_ADDITIONAL);
			return tag + tag2;
		}
```

实体级和玩家级的此 tag 值求和作为最终攻击加成。controller 为 null 时直接返回实体自身值。

### Player.cs — tag 变更路由（行: 1682-1690）

```csharp
				else if (tag <= GAME_TAG.HERO_ATTACK_GIVEN_ADDITIONAL)
				{
					if (tag != GAME_TAG.CORPSES_SPENT_THIS_GAME)
					{
						if (tag != GAME_TAG.HERO_ATTACK_GIVEN_ADDITIONAL)
						{
							return;
						}
						goto IL_3E0;
					}
				}
```

tag 变更路由中的分支——当此 tag 变更时跳转到 IL_3E0 执行 UI 刷新逻辑。

### GAME_TAG.cs — 枚举定义（行: 499）

```csharp
		HERO_ATTACK_GIVEN_ADDITIONAL = 2776,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_ARMOR_GIVEN_ADDITIONAL | 2778 | Entity.cs 中相邻的同类方法 GetArmorBonus()——相同模式的实体级+玩家级值求和 |
| HERO_POWER_DOUBLE | 366 | 同一文件相邻的 GetDoubleHealing 方法中使用——类似的 bonus 计算模式 |

## 值语义

**类型**：整数（攻击力加成）

| 值 | 含义 |
|----|------|
| 0 | 无额外攻击力加成 |
| N > 0 | 英雄获得 N 点额外攻击力 |

写入方推测在服务端（对局中根据英雄/装备动态设置），客户端只读。
