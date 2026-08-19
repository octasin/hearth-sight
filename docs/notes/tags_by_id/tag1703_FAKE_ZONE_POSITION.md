# FAKE_ZONE_POSITION (1703)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 5 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag）

## 机制

FAKE_ZONE_POSITION 是 FAKE_ZONE (1702) 的配对 tag——临时覆写实体在区域内的位置（zone position），而不改变服务端实际报告的 ZONE_POSITION 值。

核心逻辑在 `EntityBase.GetZonePosition()` 中：先读 FAKE_ZONE_POSITION，若值 > 0 则返回它；否则回退到 ZONE_POSITION。与 FAKE_ZONE 的优先级逻辑一致，但判定条件是"大于 0"而非"不等于 INVALID"——这意味着值 0 被视为"未设置"，回退到实际 ZONE_POSITION。

在 `ZoneMgr` 中多处位置比较逻辑中，FAKE_ZONE_POSITION 与 FAKE_ZONE 以相同模式处理——当 tag 变更列表中包含 FAKE_ZONE_POSITION 时，触发实体区域/位置更新。Card.cs 中通过 `tag - GAME_TAG.FAKE_ZONE <= 1` 算术检查一起处理 FAKE_ZONE 和 FAKE_ZONE_POSITION（隐式引用，通过相邻 tag ID 检测——此处 index 按字面量 `GAME_TAG.FAKE_ZONE` 收录，未将其归入 1703 的直接调用点）。

写入方未在客户端代码中直接出现——FAKE_ZONE_POSITION 的值由服务端通过 tag 变更消息下发，客户端只读取和响应。

## 代码引用

### EntityBase.cs — `GetZonePosition()`（行：889-897）

```csharp
public int GetZonePosition()
{
	int tag = this.GetTag(GAME_TAG.FAKE_ZONE_POSITION);
	if (tag > 0)
	{
		return tag;
	}
	return this.GetTag(GAME_TAG.ZONE_POSITION);
}
```

FAKE_ZONE_POSITION 的核心消费点。值 > 0 时优先返回；否则回退到 ZONE_POSITION。

### ZoneMgr.cs — 区域变更处理（行：1399, 1483, 1592）

三处 tag 变更检测逻辑，以相同模式处理——在排除 FAKE_ZONE 后检查是否为 FAKE_ZONE_POSITION，若是则跳转到区域/位置更新逻辑：

```csharp
// 行 1397-1409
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

// 行 1481-1493（相同模式）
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

// 行 1590-1602（相同模式）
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
```

### ZoneMgr.cs — 区域匹配中的位置覆写（行：2564-2568）

```csharp
int tag2 = entity.GetTag(GAME_TAG.FAKE_ZONE_POSITION);
if (tag2 > 0)
{
	num2 = tag2;
}
```

在判断实体是否匹配当前 zone 时，FAKE_ZONE_POSITION > 0 时覆写实体的 zone position，使位置比较使用覆写值。

### 隐式引用 — Card.cs 行 3185

```csharp
if (tag - GAME_TAG.FAKE_ZONE <= 1)
{
	this.SetPredictedZonePosition(0);
```

`tag - GAME_TAG.FAKE_ZONE <= 1` 的算术检查同时覆盖 FAKE_ZONE(1702) 和 FAKE_ZONE_POSITION(1703)——两者 ID 相邻，差值 0 或 1 时触发。index 按直接字面量 `GAME_TAG.FAKE_ZONE` 收录，未将 Card.cs:3185 归入 1703 的直接调用点。记为隐式引用（通过 FAKE_ZONE 相邻检查）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FAKE_ZONE | 1702 | 配对使用——同时覆写 zone 和 position。Card.cs:3185 用算术检查一起处理（隐式引用） |
| FAKE_CONTROLLER | 2032 | ZoneMgr 中与 FAKE_ZONE/FAKE_ZONE_POSITION 并列处理的第三个覆写 tag |
| ZONE_POSITION | — | FAKE_ZONE_POSITION 优先于 ZONE_POSITION；值 ≤0 时回退 |
| ZONE | — | FAKE_ZONE 覆写对象 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| ≤ 0 | 未设置——回退到 ZONE_POSITION tag 的实际值 |
| > 0 | 临时覆写位置——实体被视为位于此 zone position |

值代表区域内的序号位置（1-based，因 0 用作"未设置"标记）。写入方未在客户端代码中，值由服务端下发。
