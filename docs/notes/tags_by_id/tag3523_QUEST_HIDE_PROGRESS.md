# QUEST_HIDE_PROGRESS (3523)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 32 records (CARD_TAG.json) | `_query_card_tag.py` → 32 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

此 tag 用于隐藏任务进度条（Objectives Banner）的文本显示。当一张卡牌（通常为任务/支线任务）携带此 tag 时，客户端在渲染任务横幅文本时检测到该 tag 存在，直接返回空字符串，从而不显示进度数。

在 `Entity.cs` 的 Objective Banner 文本构建逻辑中，此 tag 的检查位于 `QUEST_PROGRESS` 检查之后。对于特定卡牌（如 "ETC_335"），系统有特殊的进度文本格式；对于其他任务卡牌，系统通常显示"X/Y"格式的进度。但如果卡牌携带 `QUEST_HIDE_PROGRESS`，则无论实际进度如何，都返回空字符串——即完全隐藏进度显示。

此 tag 是纯客户端的 UI 显示控制标记。值的来源为 dbf（`CARD_TAG` 表），在卡牌数据中静态配置，运行时不变。

### 值的来源

dbf 静态配置：`CARD_TAG` 表中 32 条记录，全部值为 1（布尔语义），分布在不重复的 32 张卡牌上。写入方为数据配置，非运行时代码设置。

### 生命周期

对局中不变。此 tag 在卡牌加载时从 dbf 数据中获取，整个对局期间维持初始值。客户端在渲染任务横幅文本时读取。

## 代码引用

### Entity.cs — Objective Banner 文本构建（行：1676）
```csharp
if (base.HasTag(GAME_TAG.QUEST_HIDE_PROGRESS))
{
	return "";
}
string result;
if (num > 0)
{
	int num2 = num - base.GetTag(GAME_TAG.QUEST_PROGRESS);
	result = ((this.GetEntityDef() != null && this.GetEntityDef().HasTag(GAME_TAG.BACON_SHOW_REFRESH_LEFT_BANNER)) ? GameStrings.Format("GLUE_OBJECTIVES_BANNER_REFRESH", new object[]
	{
		num2
	}) : GameStrings.Format("GLUE_OBJECTIVES_BANNER", new object[]
	{
		num2
	}));
```

在目标横幅文本构建函数中（行 1676），`HasTag(QUEST_HIDE_PROGRESS)` 为真时直接返回空字符串 `""`，跳过后续所有进度格式化逻辑。这是该 tag 在客户端唯一的使用场景——纯 UI 显示开关。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUEST_PROGRESS | 534 | 同一函数中读取的任务当前进度，隐藏进度时此值依然存在但不显示 |
| BACON_SHOW_REFRESH_LEFT_BANNER | 3982 | 同一函数中影响横幅文本格式的 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1（HasTag 为 true） | 隐藏任务进度文本，横幅不显示进度数字 |
| 0 或未设置（HasTag 为 false） | 正常显示任务进度（"X/Y" 或特殊格式） |

dbf 中 32 条记录全部为值 1，无零值记录——此 tag 仅在有需要隐藏进度时才设置。
