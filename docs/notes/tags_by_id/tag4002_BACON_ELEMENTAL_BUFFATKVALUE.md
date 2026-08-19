# BACON_ELEMENTAL_BUFFATKVALUE (4002)

> **Tier 1** | depth=minimal | 🟡 部分可见（仅 enum_only 引用）
> `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

BACON_ELEMENTAL_BUFFATKVALUE 是酒馆战棋（Battlegrounds）元素（Elemental）种族 tooltip 的攻击力 buff 参数标记。当 tooltip 面板渲染元素 tooltip 时，`GetTagsForBuffTooltip()` 将 key `BACON_ELEMENTAL_TOOLTIP` (4197) 映射到此 tag — tooltip 系统随后通过 `player2.GetTag(4002)` 读取其值，格式化为 "+X/+Y" 字符串展示在 tooltip 中。

tag 本身不驱动游戏逻辑，仅作为 tooltip 数据管道中的参数标记：告诉 UI 系统从哪个 tag 读取元素 buff 的攻击力数值。值的写入方未在客户端代码中 — 推测由服务端在酒馆战棋对局中根据元素 buff 效果动态设置。

## 代码引用

### TooltipPanelManager.cs — `GetTagsForBuffTooltip()`（行：1475-1497）

```csharp
private void GetTagsForBuffTooltip(GAME_TAG tagTooltip, out GAME_TAG atkTag, out GAME_TAG healthTag)
{
	atkTag = GAME_TAG.TAG_NOT_SET;
	healthTag = GAME_TAG.TAG_NOT_SET;
	if (tagTooltip == GAME_TAG.BACON_TAVERN_SPELL_TOOLTIP)
	{
		atkTag = GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE;
		healthTag = GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE;
		return;
	}
	if (tagTooltip == GAME_TAG.BACON_ELEMENTAL_TOOLTIP)
	{
		atkTag = GAME_TAG.BACON_ELEMENTAL_BUFFATKVALUE;
		healthTag = GAME_TAG.BACON_ELEMENTAL_BUFFHEALTHVALUE;
		return;
	}
	if (tagTooltip == GAME_TAG.BACON_PIRATE_TOOLTIP)
	{
		atkTag = GAME_TAG.BACON_PIRATE_BUFFATKVALUE;
		healthTag = GAME_TAG.BACON_PIRATE_BUFFHEALTHVALUE;
		return;
	}
}
```

`GetTagsForBuffTooltip` 是一个工厂方法：根据 tooltip 关键词 tag 返回对应的攻击力/生命值 buff 参数 tag。BACON_ELEMENTAL_BUFFATKVALUE 是元素种族的攻击力 buff 参数标记，与 BACON_ELEMENTAL_BUFFHEALTHVALUE 配对使用。

### TooltipPanelManager.cs — `SetupKeywordPanelIfNecessary()`（行：1616-1631）

```csharp
GAME_TAG enumTag;
GAME_TAG enumTag2;
this.GetTagsForBuffTooltip(tag, out enumTag, out enumTag2);
int tag2 = player2.GetTag(enumTag);
int tag3 = player2.GetTag(enumTag2);
string keywordName3 = GameStrings.GetKeywordName(tag);
string text4 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
string arg2 = "+" + tag2.ToString() + "/+" + tag3.ToString();
if (text4 == null)
{
	Log.Gameplay.PrintError("TooltipPanelManager.SetupKeywordPanelIfNecessary(): Unable to load Elemental bonus text.", Array.Empty<object>());
	return false;
}
text4 = string.Format(text4, arg2);
this.SetupTooltipPanel(keywordName3, text4);
return true;
```

调用方代码：`GetTagsForBuffTooltip` 返回后，tooltip 系统通过 `player2.GetTag(enumTag)` 实际读取 tag 4002 的值，与健康值一起格式化为 "+X/+Y" 字符串，传入 tooltip 面板展示。

### GAME_TAG.cs — 枚举定义（行：357）

```csharp
BACON_ELEMENTAL_BUFFATKVALUE = 4002,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_ELEMENTAL_BUFFHEALTHVALUE | 4001 | 同一 tooltip 组，分别作为 atkTag 和 healthTag 的参数标记 |
| BACON_ELEMENTAL_TOOLTIP | 4197 | tooltip 关键词，触发 atkTag/healthTag 的参数查找 |
| BACON_PIRATE_BUFFATKVALUE | 4567 | 海盗种族 tooltip 中对应的 atkTag - 相同 UI 模式 |

## 值语义

**类型**：数值（从 TooltipPanelManager 代码推断 — 值通过 `player2.GetTag()` 读取后作为 `+N` 格式化）

| 值 | 含义 |
|----|------|
| 0 | 无元素 buff 攻击力加成 |
| 正整数 | 元素获得 +N 攻击力（具体数值由服务端在对局中动态设置） |

写入方未在客户端代码中 — 推测由服务端根据酒馆战棋对局中的元素 buff 效果设置。
