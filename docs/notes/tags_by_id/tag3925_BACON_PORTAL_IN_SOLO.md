# BACON_PORTAL_IN_SOLO (3925)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记当前酒馆战棋对局在单人模式（solo）下是否启用双人传送门（Duos portal）UI。在正常的双人模式（Duos）中，传送门总是启用；此 tag 允许在非双人模式下（如特殊单人活动）也显示传送门界面。

此 tag 在两个场景中使用：
- **传送门加载**：`LoadDuosPortal()` 决定是否实例化双人传送门 prefab，以便玩家查看和传送到队友棋盘。
- **卡组工具提示**：在获取酒馆战棋卡组工具提示内容时，决定是否走双人相关的提示路径。

值的来源：此 tag 在客户端代码中仅被读取（HasTag），写入方未在客户端代码中。值应为服务端根据对局配置设置。

### 生命周期

对局加载时读取，决定 UI 元素的初始化和显示。对局过程中不会变化。

## 代码引用

### TB_BaconShop.cs — 卡组工具提示（行：308）

```csharp
if (index != 2)
{
	return (GameMgr.Get().IsBattlegroundDuoGame() || base.HasTag(GAME_TAG.BACON_PORTAL_IN_SOLO)) && 
		this.GetFriendlyDeckTooltipContent(ref headline, ref description, index - 3);
}
```

在非双人模式对局中，如果 GameEntity 存在此 tag，仍然走双人模式相关的工具提示路径（如显示队友卡组信息）。正常双人模式 `IsBattlegroundDuoGame()` 为 true 时也会走此路径。

### TB_BaconShop.cs — `LoadDuosPortal()`（行：2177）

```csharp
private void LoadDuosPortal()
{
	if (!GameMgr.Get().IsBattlegroundDuoGame() && !base.HasTag(GAME_TAG.BACON_PORTAL_IN_SOLO))
	{
		return;
	}
	if (this.m_duosPortal != null)
	{
		this.m_duosPortal.ApplyTeammateHeroTexture("SwapTexture");
		return;
	}
	AssetLoader.Get().InstantiatePrefab("BaconFX_Duos_DeckPortal.prefab:9bef8e7ceedeb084496e70350a5db112", ...);
```

决定是否加载双人传送门 UI。双人模式下始终加载，单人模式下仅当此 tag 存在时加载。传送门允许玩家查看队友棋盘。

## 关联 tag

无明确关联 tag。

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 单人模式下启用双人传送门 UI |
| 不存在（HasTag = false） | 单人模式下不显示双人传送门 |

值由服务端在 GameEntity 上设置，客户端仅做存在性检测。
