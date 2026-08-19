# BACON_SHOW_REFRESH_LEFT_BANNER (3982)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG) | `_query_card_tag.py` → 1 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

控制酒馆战棋任务进度横幅（banner）的文本格式。当此 tag 存在于实体定义（EntityDef）上时，任务进度横幅使用 "Refresh" 变体的本地化字符串（`GLUE_OBJECTIVES_BANNER_REFRESH`），而非默认格式（`GLUE_OBJECTIVES_BANNER`）。

在 `Entity.GetObjectivesBannerText()` 中，通过检查 EntityDef 而非实体本身来判断使用哪种文本格式。"Refresh" 横幅通常带有"刷新"语义，提示玩家还剩余多少次刷新机会。

值的来源：1 张卡牌在 dbf 中配置了此 tag（card_tag_count = 1）。写入方为卡牌数据静态配置。

### 生命周期

实体定义创建时从卡牌数据加载。对局中根据实体定义（不随运行时状态变化）读取。

## 代码引用

### Entity.cs — `GetObjectivesBannerText()`（行：1681-1690）

```csharp
if (num > 0)
{
	int num2 = num - base.GetTag(GAME_TAG.QUEST_PROGRESS);
	result = ((this.GetEntityDef() != null && this.GetEntityDef().HasTag(GAME_TAG.BACON_SHOW_REFRESH_LEFT_BANNER)) 
		? GameStrings.Format("GLUE_OBJECTIVES_BANNER_REFRESH", new object[] { num2 }) 
		: GameStrings.Format("GLUE_OBJECTIVES_BANNER", new object[] { num2 }));
}
else
{
	result = GameStrings.Format("GLUE_OBJECTIVES_BANNER_UNKNOWN", Array.Empty<object>());
}
```

当进度 > 0 时（`num > 0`），根据 EntityDef 是否拥有此 tag 选择不同的本地化字符串模板。`GLUE_OBJECTIVES_BANNER_REFRESH` 用于显示剩余刷新次数，`GLUE_OBJECTIVES_BANNER` 用于通用进度显示。

## 关联 tag

无明确关联 tag。

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 任务横幅使用 Refresh 文本格式，显示剩余刷新次数 |
| 不存在（HasTag = false） | 使用默认任务进度横幅格式 |

dbf 记录：1 张卡牌。
