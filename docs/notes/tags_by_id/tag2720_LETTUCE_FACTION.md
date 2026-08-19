# LETTUCE_FACTION (2720)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 4 call sites
> `_query_dbf_tag.py` → 472 records (CARD_TAG.json) | `_query_card_tag.py` → 472 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

LETTUCE_FACTION 标记佣兵（Lettuce/Mercenaries）卡牌的阵营（Faction）。值为 `TAG_LETTUCE_FACTION` 枚举，范围 NONE=0 到 7 个阵营值（1-7）。

客户端在 4 个文件中消费此 tag，均为读取用途：

1. **Actor.cs** — 阵营横幅渲染：`GetTag<TAG_LETTUCE_FACTION>(LETTUCE_FACTION)` 获取阵营枚举值，若值 > NONE 则激活 faction banner background 和对应阵营图标。在酒馆战棋模式下还受 `BACON_FACTION_BANNERS_ENABLED`（4383）控制是否显示。

2. **CollectibleCard.cs** — 收藏系统：`MercenaryFaction` 属性读取此 tag，用于收藏界面展示佣兵的阵营标签。

3. **LettuceMissionEntity.cs** — 佣兵任务 tooltip：读取 tag 值，若非 0 则查找 `GLUE_LETTUCE_FACTION_` 前缀的本地化字符串用于任务界面的阵营提示。

4. **TooltipPanelManager.cs** — Tooltip 渲染：在 `SetupKeywordPanelIfNecessary` 中检查 `tag == GAME_TAG.LETTUCE_FACTION`，渲染阵营关键词面板。

dbf 472 条 CARD_TAG 记录覆盖 7 个不同值（值分布：1=107, 2=92, 3=122, 4=22, 5=58, 6=49, 7=22）。客户端仅读取此 tag。写入方推测在服务端（dbf 导入时根据卡牌设计静态设置），客户端只读。

## 代码引用

### Actor.cs — 阵营横幅渲染（行: 3051-3067）

```csharp
			bool flag = GameMgr.Get().IsBattlegrounds();
			GameEntity gameEntity = (GameState.Get() == null) ? null : GameState.Get().GetGameEntity();
			if (flag && gameEntity != null && !gameEntity.HasTag(GAME_TAG.BACON_FACTION_BANNERS_ENABLED))
			{
				this.m_factionBannerBackground.SetActive(false);
				return;
			}
			TAG_LETTUCE_FACTION tag = entityDef.GetTag<TAG_LETTUCE_FACTION>(GAME_TAG.LETTUCE_FACTION);
			bool flag2 = tag > TAG_LETTUCE_FACTION.NONE;
			int num = 0;
			this.m_factionBannerBackground.SetActive(flag2);
			foreach (Actor.FactionObject factionObject in this.m_factionBannerIcons)
			{
				bool flag3 = factionObject.m_faction == tag && flag2;
				if (factionObject.m_banner != null)
				{
					factionObject.m_banner.SetActive(flag3);
```

强转为 `TAG_LETTUCE_FACTION` 枚举后判断是否 > NONE 来决定阵营横幅的显示。酒馆战棋中若 `BACON_FACTION_BANNERS_ENABLED`（4383）未设置，则横幅关闭。

### CollectibleCard.cs — MercenaryFaction 属性（行: 197-202）

```csharp
		public TAG_LETTUCE_FACTION MercenaryFaction
		{
			get
			{
				return this.m_EntityDef.GetTag<TAG_LETTUCE_FACTION>(GAME_TAG.LETTUCE_FACTION);
			}
		}
```

收藏系统中获取佣兵阵营的属性访问器，强转为枚举类型返回。

### LettuceMissionEntity.cs — 佣兵任务 tooltip（行: 735-744）

```csharp
				int tag = entity.GetTag(GAME_TAG.LETTUCE_FACTION);
				if (tag != 0)
				{
					string str = "GLUE_LETTUCE_FACTION_";
					TAG_LETTUCE_FACTION tag_LETTUCE_FACTION = (TAG_LETTUCE_FACTION)tag;
					string key = str + tag_LETTUCE_FACTION.ToString();
					string text = GameStrings.Get("GLUE_LETTUCE_FACTION");
					string text2 = GameStrings.Get(key);
					if (!string.IsNullOrEmpty(text) && !string.IsNullOrEmpty(text2))
					{
```

任务 tooltip 中将 tag 整数值强转为 `TAG_LETTUCE_FACTION` 枚举后拼接 `GLUE_LETTUCE_FACTION_` 前缀查找本地化字符串。

### TooltipPanelManager.cs — 阵营关键词面板（行: 1651-1660）

```csharp
				else if (tag == GAME_TAG.LETTUCE_FACTION && (num != 0 || num2 != 0))
				{
					string str = "GLUE_LETTUCE_FACTION_";
					TAG_LETTUCE_FACTION tag_LETTUCE_FACTION = (TAG_LETTUCE_FACTION)num;
					string key = str + tag_LETTUCE_FACTION.ToString();
					string text6 = GameStrings.Get("GLUE_LETTUCE_FACTION");
					string text7 = GameStrings.Get(key);
					if (!string.IsNullOrEmpty(text6) && !string.IsNullOrEmpty(text7))
					{
						this.SetupTooltipPanel(text6, text7);
```

Tooltip 系统中阵营关键词面板的渲染逻辑。在多个 tag 判断的 else-if 链中，当 tag 匹配且值为非零时创建阵营 tooltip。

### GAME_TAG.cs — 枚举定义（行: 2101）

```csharp
		LETTUCE_FACTION = 2720,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 472 | 值分布: 1=107, 2=92, 3=122, 4=22, 5=58, 6=49, 7=22; isReferenceTag: 0 |

全量来自 CARD_TAG，无其他 dbf 来源。值为 `TAG_LETTUCE_FACTION` 枚举值（1-7）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_FACTION_BANNERS_ENABLED | 4383 | Actor.cs 中的前置条件——酒馆战棋模式下此 tag 控制阵营横幅是否启用 |

## 值语义

**类型**：TAG_LETTUCE_FACTION 枚举

| 值 | 含义 |
|----|------|
| 0 (NONE) | 无阵营 |
| 1-7 | 对应 7 个不同佣兵阵营，通过 `GLUE_LETTUCE_FACTION_` 前缀字符串本地化 |

写入方推测在服务端（dbf 导入时设置），客户端只读。
