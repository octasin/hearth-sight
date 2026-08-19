# AI_MUST_PLAY (367)

## 机制

AI_MUST_PLAY 是"自动施放"关键字（KEYWORD_TEXT 记录：`m_noteDesc: "Auto-cast"`, `m_name: "GLOBAL_KEYWORD_AUTOCAST"`）。注意 GAME_TAG 枚举名为 "AI_MUST_PLAY" 但 KEYWORD_TEXT 文本名为 "Auto-cast"——两者语义有差异："AI_MUST_PLAY" 暗示该关键字仅对 AI 控制角色有效（AI 必须打出），"Auto-cast" 暗示通用的自动施放机制。推测从游戏常识，具有此关键字的英雄技能会在 AI 控制的角色满足条件时自动施放，而非等待手动点击。自动施放的具体触发条件（回合开始？特定游戏状态？）由服务端 power 脚本控制，客户端不可得。

客户端代码中此 tag 的使用仅限于 TooltipPanelManager 中的关键字提示面板逻辑——属于 `enum_only` 引用（仅引用 GAME_TAG 枚举值进行 tag 比较，非 HasTag/GetTag/SetTag 消费代码）：

1. 在提示面板初始化时，如果 tag 是 AI_MUST_PLAY 且实体是英雄技能（`IsHeroPower()`），则设置关键字提示面板。
2. 在提示面板显示时，如果 tag 是 AI_MUST_PLAY 且当前是游戏场景，会检查控制者是否为 AI。如果控制者不是 AI（即人类玩家），则隐藏此关键字提示——推测因为人类玩家不需要看到"自动施放"的提示。

值的来源：CARD_TAG.json 中有 204 条记录（均为 `tagValue: 1`），其中 181 条带 `isPowerKeywordTag: 1`（直接拥有此关键字）、1 条带 `isReferenceTag: 1`（被其他卡牌引用）。KEYWORD_TEXT.json 中有 1 条本地化记录。大量记录表明这是广泛使用的关键字。

自动施放的具体触发逻辑由服务端 power 脚本控制，客户端不可得。

### 生命周期

推测在卡牌初始化时根据 dbf 数据设置，对局过程中不变。客户端仅在提示面板显示时读取此 tag 的枚举值进行比较，不读写 tag 值本身。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1149）
```csharp
AI_MUST_PLAY,
```
枚举值隐式递增自 `HERO_POWER_DOUBLE = 366`，因此 `AI_MUST_PLAY = 367`。

### TooltipPanelManager.cs -- 关键字面板初始化（行：1428）
```csharp
else if (tag == GAME_TAG.AI_MUST_PLAY)
{
	if (mainEntityBaseForKeyword.IsHeroPower())
	{
		this.SetupKeywordPanelIfNecessary(entityInfo, tag);
	}
}
```
仅当实体是英雄技能时才显示 AI_MUST_PLAY 关键字面板。

### TooltipPanelManager.cs -- 关键字面板显示条件（行：1994）
```csharp
if (tag == GAME_TAG.AI_MUST_PLAY && SceneMgr.Get().GetMode() == SceneMgr.Mode.GAMEPLAY)
{
	int controllerId5 = entityBase.GetControllerId();
	Player player4 = GameState.Get().GetPlayer(controllerId5);
	if (player4 != null && !player4.IsAI())
	{
		return false;
```
仅当控制者是 AI 时才显示此关键字提示——因为"自动施放"对人类玩家无实际意义。

注意：客户端 4093 个 .cs 文件中未找到 HasTag/GetTag/SetTag 对 AI_MUST_PLAY 的直接消费调用（仅有 `enum_only` 引用）。消费逻辑在服务端。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_POWER | 380 | 推测：AI_MUST_PLAY 用于英雄技能的自动施放，代码中通过 `IsHeroPower()` 限定仅英雄技能可显示此关键字面板 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 英雄技能具有自动施放关键字（isPowerKeywordTag）或被引用为与自动施放相关（isReferenceTag） |
| 0 | 无自动施放关键字 |
