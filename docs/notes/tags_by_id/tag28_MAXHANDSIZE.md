# MAXHANDSIZE (28)

## 机制

MAXHANDSIZE 是最大手牌数量。它控制玩家手牌的上限——当手牌达到此数量后，超过上限的卡牌无法进入手牌（从游戏常识，会被"烧毁"或阻止抽牌）。其值默认为 10（标准手牌上限，来自游戏常识），但在特定对局或效果下可能被修改。

客户端代码中的消费逻辑有两处：

1. **手牌工具提示**（InputManager.cs）：当手牌数量达到 MAXHANDSIZE 时，工具提示显示"手牌已满"（`GAMEPLAY_TOOLTIP_HAND_FULL_HEADLINE`）而非通常的手牌计数提示。这是 UI 层面的手牌满提示。

2. **双生法术/微缩手牌空间**（TwinspellHoldSpell.cs）：在加载假的双生法术/微缩替身 actor 时，计算手牌剩余空间。通过 `handSpaceOverride`（或 `num` / `tag`）与 MAXHANDSIZE 比较，确保假 actor 不会超出最大手牌限制。如果超出，会裁剪掉超出部分的替代卡牌（`list.GetRange(0, num3)`）。

值的来源：CARD_TAG.json 和 dbf 中均无此 tag 的记录。其值由游戏规则在运行时设定（默认 10），可通过卡牌效果修改。MAXHANDSIZE 是玩家级别的 tag（通过 `GetFriendlySidePlayer().GetTag()` 读取），而非卡牌级别。

### 生命周期

tag 存在于玩家实体上。在对局初始化时设置为默认值（10），可能被某些卡牌效果修改。客户端只读取，不写入。

## 代码引用

### InputManager.cs — 手牌工具提示（行：5026）
```csharp
if (num >= friendlySidePlayer.GetTag(GAME_TAG.MAXHANDSIZE))
{
	headline = GameStrings.Get("GAMEPLAY_TOOLTIP_HAND_FULL_HEADLINE");
	description = GameStrings.Format(key2, new object[]
	{
		num
	});
}
```
当手牌数量 >= MAXHANDSIZE 时，工具提示显示"手牌已满"而非普通计数。

### TwinspellHoldSpell.cs — `LoadFakeTwinspellActor()` 手牌空间计算（行：84, 198）
```csharp
// 行 84：计算手牌空间（Clamp 到 MAXHANDSIZE 范围内）
int playerMaxHandSize = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.MAXHANDSIZE);
handSpaceOverride = Math.Clamp(handSpaceOverride, 0, playerMaxHandSize);

// 行 198：若超出上限则裁剪替身列表
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.MAXHANDSIZE);
if (num >= tag)
{
	int num2 = num - tag;
	int num3 = list.Count - num2;
	list = list.GetRange(0, num3);
	this.m_numFakeActorsGoingToLoad = num3;
}
```
两处均用于计算手牌空间：Clamp 确保手牌空间计算在 MAXHANDSIZE 范围内；裁剪确保超出部分不会尝试加载。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STARTHANDSIZE | 29 | GAME_TAG.cs 中相邻定义（行 119），但作用不同——STARTHANDSIZE 控制起手抽牌数量，MAXHANDSIZE 控制手牌数量上限 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 10 | 标准最大手牌数（来自游戏常识） |
| 其他值 | 被效果修改后的手牌上限 |

具体值分布需查询运行时数据或服务端配置。CARD_TAG.json 中无此 tag 记录，值不在 dbf 中静态定义。
