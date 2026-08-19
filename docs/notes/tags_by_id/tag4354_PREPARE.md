# PREPARE (4354)

## 机制

PREPARE 是"准备"关键字（KEYWORD_TEXT 记录：`m_name: "GLOBAL_KEYWORD_PREPARE"`）。具有此关键字的卡牌可以在手牌中进行"准备"操作——一种牌库内动作（Deck Action），与交易（TRADEABLE）和锻造（FORGE）属于同类机制。

客户端代码中有四处消费逻辑：

1. **牌库动作分类**（Network.cs）：`IsDeckActionOption()` 方法将 PREPARE 与 TRADEABLE、FORGE、BACON_DUO_PASSABLE 并列，判断一个 PowerKeyword 是否为牌库内动作选项。这确认了 PREPARE 属于"在手牌中点击使用、不直接打出"的机制家族。

2. **准备动画/状态清理**（Card.cs）：`WaitAndPrepareCard()` 协程在执行准备操作后，将实体的 PREPARE tag 设为 0（`SetTag(GAME_TAG.PREPARE, 0)`）。从代码上下文看，准备完成后清理此标记。

3. **提示面板**（TooltipPanelManager.cs）：`SetupKeywordPanelIfNecessary()` 方法处理 PREPARE 相关 tag 的关键字提示显示。使用三态机制——PREPARE（未开始）、PREPARING（进行中）、PREPARED（已完成）——通过 PREPARING 和 PREPARED 的值决定显示哪个状态的关键字文本。PREPARED 的值减 1 后作为格式化参数（`num9 = tag6 - 1`）传入关键字文本；PREPARED 原值的具体语义（次数？目标数？其他？）在客户端代码中未明确。

4. **状态查询**（EntityBase.cs）：`IsPrepareable()` 方法直接返回 `HasTag(GAME_TAG.PREPARE)`，表明具有 PREPARE tag 的实体即为可准备。该方法在 EntityBase 上定义，因此不限于随从——任何实体类型都可能具有此 tag。

值的来源：CARD_TAG.json 中有 4 条记录（均为 `tagValue: 1`），全部带 `isPowerKeywordTag: 1`（2 条同时带 `isReferenceTag: 1`）。KEYWORD_TEXT.json 中有 1 条本地化记录。

### 生命周期

tag 值在 dbf 中静态定义为 1（表示卡牌具有准备关键字）。在准备动画执行后，客户端代码将其设为 0（Card.cs 行 10490），推测表示准备操作已完成、tag 需要被清除。准备操作的具体逻辑（效果触发、法力消耗等）由服务端 power 脚本控制，客户端不可得。

## 代码引用

### Network.cs — `IsDeckActionOption()`（行：12204）
```csharp
public bool IsDeckActionOption()
{
	GAME_TAG powerKeyword = this.PowerKeyword;
	return powerKeyword == GAME_TAG.TRADEABLE || powerKeyword == GAME_TAG.FORGE || powerKeyword == GAME_TAG.PREPARE || powerKeyword == GAME_TAG.BACON_DUO_PASSABLE;
}
```
PREPARE 被归类为牌库内动作选项，与可交易、锻造等机制并列。这定义了 PREPARE 的机制类别：手牌中可点击执行的非直接打出操作。

### Card.cs — `WaitAndPrepareCard()`（行：10490）
```csharp
actor.GetEntity().SetTag(GAME_TAG.PREPARE, 0);
actor.UpdateAllComponents(true);
this.SetDoNotSort(false);
ZoneHand zoneHand = this.GetZone() as ZoneHand;
if (zoneHand != null)
{
	zoneHand.ClearDeckActionEntity();
	zoneHand.UpdateLayout(null, true);
}
```
准备动画/操作完成后，将 PREPARE tag 重置为 0，清理牌库动作实体状态，恢复手牌布局。

### EntityBase.cs — `IsPrepareable()`（行：1242）
```csharp
public bool IsPrepareable()
{
	return this.HasTag(GAME_TAG.PREPARE);
}
```
简单的状态查询：具有 PREPARE tag 的实体即为可准备。方法定义在 EntityBase 上，适用于所有实体类型。

### TooltipPanelManager.cs — `SetupKeywordPanelIfNecessary()`（行：1855）
```csharp
if (tag == GAME_TAG.PREPARE || tag == GAME_TAG.PREPARING || tag == GAME_TAG.PREPARED)
{
	bool flag2 = entityBase.GetTag(GAME_TAG.PREPARING) != 0;
	int tag6 = entityBase.GetTag(GAME_TAG.PREPARED);
	int num9 = tag6 - 1;
	GAME_TAG game_TAG = GAME_TAG.PREPARE;
	if (tag6 != 0)
	{
		game_TAG = (flag2 ? GAME_TAG.PREPARING : GAME_TAG.PREPARED);
	}
	if (tag != game_TAG)
	{
		return false;
	}
	// ... keyword name and description display
}
```
PREPARE 使用三态关键字提示系统：PREPARE（基础状态）、PREPARING（准备中）、PREPARED（已完成）。TooltipPanelManager 根据 PREPARING 和 PREPARED 的值动态选择显示哪个状态的关键字描述。PREPARED 的值（`tag6`）减 1 作为格式化参数传入文本——PREPARED 原值的语义（次数/目标数/其他）在客户端代码中未明确。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PREPARING | — | 准备进行中状态标记，与 PREPARE 共用于三态提示系统 |
| PREPARED | — | 准备已完成状态标记，其值（减 1）作为提示文本的格式化参数 |
| TRADEABLE | — | 同类牌库内动作，IsDeckActionOption() 中并列 |
| FORGE | — | 同类牌库内动作，IsDeckActionOption() 中并列 |
| BACON_DUO_PASSABLE | — | 同类牌库内动作，IsDeckActionOption() 中并列 |

注意：关联 tag 的 ID 未在本文档中确定——需查阅 GAME_TAG.cs 或其他数据源获取。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 卡牌具有准备关键字（可执行准备操作） |
| 0 | 无准备关键字，或准备操作已完成/被清除 |
