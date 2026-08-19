# ADDITIONAL_HERO_POWER_INDEX (3919)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 6 files, 8 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag, HasTag）

## 机制

为拥有多个英雄技能的实体提供索引编号，用于区分和定位不同的英雄技能。当一张卡牌拥有此 tag 时，它被视为"附加英雄技能"（additional hero power），其值指定了它是第几个附加技能（从 1 开始）。

主要作用场景：

- **英雄技能区分配**：`ZoneHeroPower` 通过此 tag 值匹配英雄技能到正确的 zone slot（`m_heroPowerIndex`），确保不同索引的技能放入不同的显示位置。
- **SetHeroPower 拦截**：在 `Player.SetHeroPower()` 中，如果传入的 heroPower 实体拥有此 tag，则不设为玩家的主英雄技能——防止附加英雄技能覆盖主技能。
- **英雄技能查找**：`Player.GetHeroPowerCardWithIndex()` 按此 tag 值精确查找指定索引的英雄技能卡牌。
- **视觉定位**：`TeammateHeroViewer` 使用此 tag 值决定英雄技能图标在队友视图中的位置。
- **法术目标获取**：`SpellUtils` 在获取法术的视觉父对象时，通过此 tag 定位正确的英雄技能卡牌作为显示附着点。
- **禁用判断**：在 `Entity.IsDisabledHeroPower()` 中，拥有此 tag 的英雄技能不受玩家级别的 `HERO_POWER_DISABLED` 影响——仅主英雄技能被禁用。
- **酒馆战棋饰品关联**：`ZoneBattlegroundTrinket` 使用此 tag 判断特定 slot 的饰品是否属于技能关联类型。

值的来源：此 tag 的值在客户端代码中仅被读取（GetTag/HasTag），写入方未在客户端代码中。值应由服务端在创建英雄技能实体时设置，对应卡牌数据中定义的技能索引。

### 生命周期

实体创建时由服务端设定，对局过程中不会改变。客户端在对局中的多个系统（UI、法术特效、zone 管理）中读取此值。

## 代码引用

### Entity.cs — `IsDisabledHeroPower()`（行：3883）

```csharp
public bool IsDisabledHeroPower()
{
	return base.IsHeroPower() && (base.HasTag(GAME_TAG.HERO_POWER_DISABLED) || 
		(this.GetController() != null && !base.HasTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX) && 
		 this.GetController().HasTag(GAME_TAG.HERO_POWER_DISABLED)));
}
```

拥有此 tag 的英雄技能不受控制器级别的 `HERO_POWER_DISABLED` 影响——仅检查自身上是否有 `HERO_POWER_DISABLED`。这保护了附加英雄技能不被主技能的禁用状态影响。

### Player.cs — `SetHeroPower()`（行：541）

```csharp
public void SetHeroPower(Entity heroPower)
{
	if (heroPower != null && heroPower.HasTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX))
	{
		return;
	}
	this.m_heroPower = heroPower;
}
```

阻止将附加英雄技能设置为玩家的主英雄技能。这是一个守卫条件——附加技能通过 `SetHeroPower` 时直接返回，不替换 `m_heroPower`。

### Player.cs — `GetHeroPowerCardWithIndex()`（行：565-573）

```csharp
public Card GetHeroPowerCardWithIndex(int index)
{
	foreach (ZoneHeroPower zoneHeroPower in ZoneMgr.Get().FindZonesOfType<ZoneHeroPower>(this.GetSide()))
	{
		Card firstCard = zoneHeroPower.GetFirstCard();
		if (!(firstCard == null) && firstCard.GetEntity() != null && 
			firstCard.GetEntity().GetTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX) == index)
		{
			return firstCard;
		}
	}
	return null;
}
```

遍历所有 HeroPower zone，按 ADDITIONAL_HERO_POWER_INDEX 值精确匹配并返回指定索引的英雄技能卡牌。

### SpellUtils.cs — 法术目标获取（行：1213-1220）

```csharp
Player controller = entity.GetController();
if (entity.HasTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX))
{
	Card heroPowerCardWithIndex = controller.GetHeroPowerCardWithIndex(
		entity.GetTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX));
	if (heroPowerCardWithIndex != null)
	{
		return heroPowerCardWithIndex.gameObject;
	}
}
```

当法术实体拥有此 tag 时，通过 `GetHeroPowerCardWithIndex` 定位对应的英雄技能卡牌，用作法术视觉效果的父 GameObject。

### TeammateHeroViewer.cs — 队友技能视图定位（行：129-138）

```csharp
int tag = actor.GetEntity().GetTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX);
if (tag == 0 && this.m_numberOfHeroPowers > 1)
{
	actor.GetCard().transform.position = this.m_altHeroPowerPos;
	actor.GetCard().transform.localScale = this.m_altHeroPowerScale;
}
else
{
	actor.GetCard().transform.position = this.m_heroPowerPos[tag];
	actor.GetCard().transform.localScale = this.m_heroPowerScale[tag];
}
```

在队友英雄视图中，根据此 tag 值将英雄技能图标定位到对应位置。tag=0 且技能数量 >1 时使用备用位置，否则使用 tag 值索引的定位数组。

### ZoneBattlegroundTrinket.cs — 饰品 zone 接纳判断（行：27）

```csharp
int tag = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6);
bool flag = tag == 3 && entity.GetTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX) >= 1;
return (this.slot == 4 && flag) || ((this.slot != 3 || !flag) && tag == this.slot);
```

在酒馆战棋中，当 `TAG_SCRIPT_DATA_NUM_6 = 3` 且此 tag ≥ 1 时，标记该实体为技能关联的饰品（flag=true），影响其归属的 trinket slot（slot 4 专用于技能关联饰品，或按 TAG_SCRIPT_DATA_NUM_6 值匹配对应 slot）。

### ZoneHeroPower.cs — Zone 接纳判断（行：44）

```csharp
public override bool CanAcceptTags(int controllerId, TAG_ZONE zoneTag, TAG_CARDTYPE cardType, Entity entity)
{
	return base.CanAcceptTags(controllerId, zoneTag, cardType, entity) && 
		cardType == TAG_CARDTYPE.HERO_POWER && 
		(entity != null && entity.GetTag(GAME_TAG.ADDITIONAL_HERO_POWER_INDEX) == this.m_heroPowerIndex);
}
```

每个 `ZoneHeroPower` 实例有一个 `m_heroPowerIndex`，仅接纳 ADDITIONAL_HERO_POWER_INDEX 值匹配的英雄技能实体。这确保了不同的附加英雄技能进入正确的 zone slot。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_POWER_DISABLED | 777 | 在 `IsDisabledHeroPower()` 中与此 tag 互斥——附加技能不受控制器级别禁用影响 |
| TAG_SCRIPT_DATA_NUM_6 | 2921 | 在 `ZoneBattlegroundTrinket` 中协同使用——值 3 且此 tag ≥1 时标记为技能关联饰品 |

## 值语义

**类型**：数值（索引）

| 值 | 含义 |
|----|------|
| 0 | 无附加索引——该英雄技能不被视为附加技能（可能为主技能或未设置） |
| N (≥1) | 第 N 个附加英雄技能，用于 zone 分配、视图定位和技能查找 |

值由服务端在实体创建时设置。在 `TeammateHeroViewer` 中，tag=0 有特殊处理（备用位置）；在其他系统中，正整数值驱动定位和匹配逻辑。
