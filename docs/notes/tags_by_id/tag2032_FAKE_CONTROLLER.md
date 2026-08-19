# FAKE_CONTROLLER (2032)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 5 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

FAKE_CONTROLLER 是一个运行时覆盖值，用于临时改变实体的控制器归属。当该 tag 被设置为正整数值时，`GetControllerId()` 返回 FAKE_CONTROLLER 的值而非真实的 CONTROLLER tag 值。

在 ZoneMgr 的 zone change 预测逻辑中，FAKE_CONTROLLER 与 FAKE_ZONE 被同等对待——两者都会触发特殊的 zone 重映射而非普通的 tag 写入。这意味着 FAKE_CONTROLLER 的变更会导致实体被重新分配到对应控制器的 zone 中，而不仅仅是更新 tag 数值。

写入方未在客户端代码中——推测此 tag 的值由服务端设置。

## 代码引用

### EntityBase.cs — `GetControllerId()` (行: 914)

```csharp
public int GetControllerId()
{
	int tag = this.GetTag(GAME_TAG.FAKE_CONTROLLER);
	if (tag > 0)
	{
		return tag;
	}
	return this.GetTag(GAME_TAG.CONTROLLER);
}
```

核心消费点。FAKE_CONTROLLER 的值在 >0 时直接替代 CONTROLLER tag 作为返回的控制器 ID。

### ZoneMgr.cs — `PredictZoneByApplyingTag()` (行: 1012)

```csharp
private void PredictZoneByApplyingTag(ZoneMgr.TempZone tempZone, global::Entity tempEntity, GAME_TAG tag, int val)
{
	if (tempEntity == null)
	{
		return;
	}
	if (tag != GAME_TAG.ZONE && tag != GAME_TAG.CONTROLLER && tag != GAME_TAG.FAKE_ZONE && tag != GAME_TAG.FAKE_CONTROLLER)
	{
		tempEntity.SetTag(tag, val);
		return;
	}
	Zone zone = tempZone.GetZone();
	bool flag = tempEntity.GetZone() == zone.m_ServerTag;
	bool flag2 = tempEntity.GetControllerId() == zone.GetControllerId();
	if (flag && flag2)
	{
```

FAKE_CONTROLLER 与 ZONE、CONTROLLER、FAKE_ZONE 被列为四个不需要直接写入 tag 的例外——这些 tag 的变更会触发 zone 重映射而非简单的 SetTag。

### ZoneMgr.cs — Zone change 处理 (行: 1403)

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
		IL_BA:
		flag2 = true;
```

Zone change 预测逻辑中，FAKE_CONTROLLER 的变化会跳转到 IL_BF 分支（独立于 FAKE_ZONE 的 flag 设置），触发 zone 级别的重新分配。

### ZoneMgr.cs — Zone change 处理 (行: 1487)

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
		IL_F0:
		flag2 = true;
```

在另一段 zone change 处理逻辑中，相同的模式再次出现——FAKE_CONTROLLER 触发独立的 zone 重映射分支（IL_F5）。

### ZoneMgr.cs — Zone change 处理 (行: 1596)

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
	IL_DC:
```

第三段 zone change 处理，FAKE_CONTROLLER 跳转到 IL_EA 分支。与前两段一致——FAKE_CONTROLLER 的变更不会被当作普通 tag 写入，而是触发 zone 级别的重映射。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CONTROLLER | 50 | FAKE_CONTROLLER 的覆盖目标——GetControllerId() 仅在 FAKE_CONTROLLER ≤ 0 时才回退到 CONTROLLER |
| FAKE_ZONE | 1702 | 与 FAKE_CONTROLLER 在 ZoneMgr 中同等对待，共同被列为需要特殊 zone 重映射的例外 tag |
| FAKE_ZONE_POSITION | 1703 | 同为 ZoneMgr 中的 fake 系列 tag，与 FAKE_CONTROLLER 和 FAKE_ZONE 一起出现但处理路径略有不同（IL_BA/IL_F0/IL_DC vs IL_BF/IL_F5/IL_EA） |

## 值语义

**类型**：数值（int）

| 值 | 含义 |
|----|------|
| 0 或负值 | 无效果——GetControllerId() 回退到 CONTROLLER (50) 的值 |
| 正整数 | 控制器 ID——直接作为 GetControllerId() 的返回值，覆盖 CONTROLLER tag 的真实值 |

值写入由服务端控制，客户端仅读取。
