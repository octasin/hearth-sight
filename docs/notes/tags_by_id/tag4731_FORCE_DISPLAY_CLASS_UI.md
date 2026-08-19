# FORCE_DISPLAY_CLASS_UI (4731)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

强制显示职业 UI 元素（职业名称、子文本），覆盖常规的"隐藏职业名"逻辑。挂载在 GameEntity 上，值为布尔标记。

在 MulliganManager 中：通常手机 UI 或 `SUPPRESS_CLASS_NAMES` 选项会移除职业名显示（`RemoveClassNames()`），但如果 GameEntity 带此 tag，则跳过移除。在 NameBanner 中：子文本淡出完成后通常隐藏子文本对象，但带此 tag 时保持显示；同时强制使用左对齐的用户名布局以配合子文本显示。

从使用场景推测，此 tag 用于某些特殊游戏模式/关卡，需要在通常不显示职业 UI 的界面中强制展示。

### 值的来源

服务端设置于 GameEntity。客户端代码中未找到 SetTag 调用。

### 生命周期

在 Mulligan 阶段（`BeginMulligan()`）和 NameBanner 淡出/定位时各读取一次。对局中不变化。

## 代码引用

### MulliganManager.cs — `BeginMulligan()`（行：3236-3240）
```csharp
GameEntity gameEntity = GameState.Get().GetGameEntity();
bool flag = gameEntity != null && gameEntity.HasTag(GAME_TAG.FORCE_DISPLAY_CLASS_UI);
if ((!UniversalInputManager.UsePhoneUI || GameState.Get().GetBooleanGameOption(GameEntityOption.SUPPRESS_CLASS_NAMES)) && !flag)
{
	Gameplay.Get().RemoveClassNames();
}
```
如果 GameEntity 带此 tag（flag=true），即使手机 UI 或 SUPPRESS_CLASS_NAMES 选项生效，也不移除职业名显示。

### NameBanner.cs — `OnSubtextFadeComplete()`（行：243-247）
```csharp
GameEntity gameEntity = GameState.Get().GetGameEntity();
if (gameEntity == null || !gameEntity.HasTag(GAME_TAG.FORCE_DISPLAY_CLASS_UI))
{
	this.m_currentSubtext.gameObject.SetActive(false);
}
```
子文本淡出后，除非 GameEntity 带此 tag，否则隐藏子文本对象。

### NameBanner.cs — 手游 NameBanner 定位（行：559-569）
```csharp
GameEntity gameEntity = GameState.Get().GetGameEntity();
bool flag2 = gameEntity != null && gameEntity.HasTag(GAME_TAG.FORCE_DISPLAY_CLASS_UI);
if (GameMgr.Get().IsTraditionalTutorial() || this.m_isGameplayNameBanner)
{
	this.SetMobilePositionOffset();
	if (flag2)
	{
		this.m_playerName.Alignment = UberText.AlignmentOptions.Left;
		this.m_subtext.Alignment = UberText.AlignmentOptions.Left;
		this.m_shouldCenterName = false;
		yield return this.UpdateSubtextImpl();
	}
```
在教程或 gameplay NameBanner 中，如果带此 tag，用户名和子文本改为左对齐并允许居中标志，更新子文本显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| (无直接关联 tag) | - | 此 tag 独立控制 UI 显示，未发现与之协同的其他 GAME_TAG |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 不存在 | 正常 UI 逻辑——手机 UI 或抑制选项时隐藏职业名 |
| 1（或非零） | 强制显示——保留职业名、子文本，使用左对齐布局 |
