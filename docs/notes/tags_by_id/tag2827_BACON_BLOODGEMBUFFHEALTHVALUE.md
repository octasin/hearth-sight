# BACON_BLOODGEMBUFFHEALTHVALUE (2827)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_BLOODGEMBUFFHEALTHVALUE 存储酒馆战棋中血宝石（Blood Gem）buff 的生命值加成量。与 `BACON_BLOODGEMBUFFATKVALUE` (1844) 配对使用——两者分别记录血宝石提供的攻击力加成和生命值加成。

客户端唯一消费点在 `TooltipPanelManager.SetupKeywordPanelIfNecessary()` 中——该方法渲染血宝石的关键词 tooltip。消费逻辑：

1. 从当前玩家读取 `BACON_BLOODGEMBUFFHEALTHVALUE` 的值（+1 后作为显示值，因为 buff 值从 0 开始表示 "+1"）
2. 将攻击/生命加成格式化为 `+N/+M` 字符串填入 tooltip 文本
3. 如果当前玩家非本地玩家，还会额外读取本地玩家的值用于比较显示（"additional" tooltip 文本）

dbf 无记录——纯运行时 tag。写入方推测在服务端（对局中血宝石 buff 效果动态设置），客户端只读。

## 代码引用

### TooltipPanelManager.cs — SetupKeywordPanelIfNecessary，血宝石 tooltip（行: 1549-1569）

```csharp
				int num5 = player.GetTag(GAME_TAG.BACON_BLOODGEMBUFFATKVALUE) + 1;
				int num6 = player.GetTag(GAME_TAG.BACON_BLOODGEMBUFFHEALTHVALUE) + 1;
				string keywordName = GameStrings.GetKeywordName(tag);
				string text = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
				string arg = "+" + num5.ToString() + "/+" + num6.ToString();
				if (text == null)
				{
					Log.Gameplay.PrintError("TooltipPanelManager.SetupKeywordPanelIfNecessary(): Unable to load Blood Gem text.", Array.Empty<object>());
					return false;
				}
				text = string.Format(text, arg);
				if (player.GetEntityId() != GameState.Get().GetLocalSidePlayer().GetEntityId())
				{
					Player localSidePlayer = GameState.Get().GetLocalSidePlayer();
					int num7 = localSidePlayer.GetTag(GAME_TAG.BACON_BLOODGEMBUFFATKVALUE) + 1;
					int num8 = localSidePlayer.GetTag(GAME_TAG.BACON_BLOODGEMBUFFHEALTHVALUE) + 1;
					if (num5 != 1 || num6 != 1 || num7 != 1 || num8 != 1)
					{
						string text2 = GameStrings.Get("GLOBAL_KEYWORD_BLOOD_GEM_TEXT_ADDITIONAL");
```

从玩家实体读取攻击/生命 buff 值，+1 转换为显示值后格式化为 `+N/+M` tooltip 字符串。敌方玩家时会额外读取本地玩家值用于对比展示。

### GAME_TAG.cs — 枚举定义（行: 347）

```csharp
		BACON_BLOODGEMBUFFHEALTHVALUE = 2827,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BLOODGEMBUFFATKVALUE | 1844 | 配对 tag——血宝石的攻击力加成值，与 2827 在同两行代码中并排读取 |

## 值语义

**类型**：整数（生命值 buff 量）

| 值 | 含义 |
|----|------|
| 0 | 血宝石提供 +1 生命值（显示值 = 值 + 1） |
| N | 血宝石提供 +(N+1) 生命值 |

写入方推测在服务端（对局中血宝石效果动态累计），客户端只读。
