# FAKE_ZONE (1702)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 8 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag）

## 机制

FAKE_ZONE 是一个临时覆写 tag，允许客户端将实体"视为"位于某个特定的游戏区域（zone），而不改变服务端实际报告的 ZONE 值。

核心逻辑在 `EntityBase.GetZone()` 中：先读 FAKE_ZONE，如果值不是 INVALID（0），则返回该值作为实体的区域；否则回退到读取 ZONE tag。这意味着 FAKE_ZONE **优先于** ZONE——只要设置了非零值，ZONE 就会被忽略。

典型使用场景是客户端区域预测（zone prediction）：在服务端的区域变更 tag 到达之前，客户端提前将实体"放入"目标区域，确保 UI 过渡平滑。`ZoneMgr.PredictZoneByApplyingTag()` 将 FAKE_ZONE 与 ZONE、CONTROLLER、FAKE_CONTROLLER 一起列为需要区域重预测的特殊 tag——当这些 tag 变更时，不直接 `SetTag`，而是重新计算预测区域。

与 `ZoneMgr` 中的多处位置比较逻辑配合，FAKE_ZONE 也影响实体在不同 zone 之间移动时的过渡动画和定位计算。在寻找变更实体所属 zone 时（行 2558），FAKE_ZONE 优先于实际 zone——若设置，则用 FAKE_ZONE 替代 `entity.GetZone()` 的结果。

写入方未在客户端代码中直接出现——FAKE_ZONE 的值由服务端通过 tag 变更消息下发，客户端只读取和响应。

## 代码引用

### EntityBase.cs — `GetZone()`（行：878-886）

```csharp
public TAG_ZONE GetZone()
{
	TAG_ZONE tag = (TAG_ZONE)this.GetTag(GAME_TAG.FAKE_ZONE);
	if (tag != TAG_ZONE.INVALID)
	{
		return tag;
	}
	return (TAG_ZONE)this.GetTag(GAME_TAG.ZONE);
}
```

FAKE_ZONE 的核心消费点。先读 FAKE_ZONE，非 INVALID 则返回它；否则回退到 ZONE。

### Card.cs — tag 变更处理（行：3185-3188）

```csharp
else if (tag <= GAME_TAG.DECK_ACTION_COST)
{
	if (tag - GAME_TAG.FAKE_ZONE <= 1)
	{
		this.SetPredictedZonePosition(0);
		goto IL_A24;
	}
```

当 tag 变更是 FAKE_ZONE(1702) 或 FAKE_ZONE_POSITION(1703) 时，重置预测区域位置为 0。通过 `tag - GAME_TAG.FAKE_ZONE <= 1` 的算术检查覆盖两个 tag。

### GameUtils.cs — 历史 tag 变更中的 zone 判定（行：1592-1597）

```csharp
TAG_ZONE tag = entity.GetTag<TAG_ZONE>(GAME_TAG.FAKE_ZONE);
if (tag != TAG_ZONE.INVALID)
{
	return tag;
}
return entity.GetZone();
```

在历史 tag 变更的 zone 判定中，同样优先使用 FAKE_ZONE。

### ZoneMgr.cs — `PredictZoneByApplyingTag()`（行：1012）

```csharp
if (tag != GAME_TAG.ZONE && tag != GAME_TAG.CONTROLLER && tag != GAME_TAG.FAKE_ZONE && tag != GAME_TAG.FAKE_CONTROLLER)
{
	tempEntity.SetTag(tag, val);
	return;
}
```

区域预测入口：ZONE、CONTROLLER、FAKE_ZONE、FAKE_CONTROLLER 四个 tag 变更时不直接 SetTag，而是触发区域重预测逻辑。

### ZoneMgr.cs — 区域变更处理 A（行：1397-1409）

```csharp
else if (name != GAME_TAG.FAKE_ZONE)
{
	if (name == GAME_TAG.FAKE_ZONE_POSITION)
	{
		goto IL_BA;
	}
	if (name != GAME_TAG.FAKE_CONTROLLER)
	{
		continue;
	}
	goto IL_BF;
}
flag = true;
continue;
```

在 tag 变更列表中检测 FAKE_ZONE，标记需要更新实体区域状态。与 FAKE_ZONE_POSITION(1703) 和 FAKE_CONTROLLER(2032) 一起处理。

### ZoneMgr.cs — 区域变更处理 B（行：1481-1493）

```csharp
else if (name != GAME_TAG.FAKE_ZONE)
{
	if (name == GAME_TAG.FAKE_ZONE_POSITION)
	{
		goto IL_F0;
	}
	if (name != GAME_TAG.FAKE_CONTROLLER)
	{
		continue;
	}
	goto IL_F5;
}
flag = true;
continue;
```

另一处 tag 变更处理中的相同模式——检测 FAKE_ZONE 以触发区域更新。

### ZoneMgr.cs — zone change 计算（行：1590-1602）

```csharp
else if (tag != GAME_TAG.FAKE_ZONE)
{
	if (tag == GAME_TAG.FAKE_ZONE_POSITION)
	{
		goto IL_DC;
	}
	if (tag != GAME_TAG.FAKE_CONTROLLER)
	{
		return zoneChange;
	}
	goto IL_EA;
}
zoneChange.SetDestinationZoneTag(entity2.GetZone());
zoneChange.SetDestinationZone(this.FindZoneForEntity(entity2));
return zoneChange;
```

在 zone change 计算中，FAKE_ZONE 变更时设置目标 zone 为当前实体的实际 zone，并查找匹配的 zone 对象。

### ZoneMgr.cs — 区域匹配中的 zone 覆写（行：2558-2563）

```csharp
TAG_ZONE tag = entity.GetTag<TAG_ZONE>(GAME_TAG.FAKE_ZONE);
if (tag != TAG_ZONE.INVALID)
{
	tag_ZONE = tag;
	num = controllerId;
}
```

在判断实体是否属于当前 zone 时，FAKE_ZONE 优先——若设置，则将实体的 zone 和 controller 都覆写为当前 zone 的值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FAKE_ZONE_POSITION | 1703 | 配对使用——同时覆写 zone 和 zone 内位置。Card.cs:3185 用算术检查一起处理 |
| FAKE_CONTROLLER | 2032 | 与 FAKE_ZONE 一起在 PredictZoneByApplyingTag 和 ZoneMgr 多处逻辑中并列处理 |
| ZONE | — | FAKE_ZONE 优先于 ZONE；INVALID 时回退到 ZONE |
| ZONE_POSITION | — | 对应位置 tag，FAKE_ZONE_POSITION 优先于它 |
| CONTROLLER | — | FAKE_CONTROLLER 与之对应；ZoneMgr 中四个 tag 作为一组处理 |

## 值语义

**类型**：枚举（TAG_ZONE）

| 值 | TAG_ZONE 常量 | 含义 |
|----|-------------|------|
| 0 | INVALID | 未设置——回退到 ZONE tag 的实际值 |
| 非零 | 对应区域枚举值 | 临时覆写——实体被视为位于此区域 |

TAG_ZONE 枚举包含 PLAY、HAND、DECK、GRAVEYARD 等值——FAKE_ZONE 可覆写为其中任意一个。写入方未在客户端代码中，值由服务端下发。
