# STATE (204)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 2 call sites
> 🟡 部分可见（仅 enum_only 引用）| `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

STATE 是一个**游戏状态枚举 tag**，用于标记实体当前的游戏状态（如回合阶段）。客户端中的唯二引用在 `Tags.cs` 的 debug/辅助方法中——当需要将 tag 值转换为可读字符串时，通过 `(TAG_STATE)val` 将 int 值强制转换为 `TAG_STATE` 枚举，并调用 `ToString()` 输出名称。

此 tag 本身不控制任何客户端可见的游戏行为——它是实体状态的数据载体，值由服务端通过 power 脚本或游戏逻辑设置。客户端仅在被要求格式化为字符串时读取其值。

## 代码引用

### Tags.cs — Tag 值到字符串转换（行：36-67）
```csharp
else if (game_TAG <= GAME_TAG.STATE)
{
	if (game_TAG == GAME_TAG.CARD_SET)
	{
		goto IL_1C3;
	}
	switch (game_TAG)
	{
	case GAME_TAG.NEXT_STEP:
		goto IL_DC;
	case GAME_TAG.CLASS:
		goto IL_150;
	case GAME_TAG.CARDRACE:
		goto IL_17E;
	case GAME_TAG.FACTION:
		goto IL_167;
	case GAME_TAG.CARDTYPE:
		goto IL_116;
	case GAME_TAG.RARITY:
		goto IL_195;
	case GAME_TAG.STATE:
		try
		{
			TAG_STATE tag_STATE = (TAG_STATE)val;
			arg2 = tag_STATE.ToString();
			goto IL_1DA;
		}
		catch (Exception)
		{
			goto IL_1DA;
		}
		break;
	default:
		goto IL_1DA;
	}
}
```

此为 Tags.cs 中一个大型 switch/case 结构的一部分，用于将 tag ID 对应的值转换为可读字符串。当 tag 为 STATE 时，值被转换为 `TAG_STATE` 枚举并输出其名称。该代码块同时处理多个枚举类型 tag（CLASS、CARDRACE、FACTION、CARDTYPE、RARITY 等），均为 enum_only 引用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TURN | 20 | 相邻枚举值（行 29），同为游戏状态系列的核心 tag |
| STEP | 19 | 相邻枚举值（行 31），同为游戏阶段标记 |
| NEXT_STEP | 198 | 同方法同一 switch 链（行 44），语义相关 |
| MULLIGAN_STATE | — | 同方法分支判断（行 74），同为状态枚举 tag |
| CARD_SET | — | 同方法中 `<= STATE` 判断的并列 tag（行 38） |

## 值语义

**类型**：枚举（TAG_STATE）

值由客户端转换为 `TAG_STATE` 枚举后调用 `ToString()` 获取字符串名称。具体枚举值和含义由 `TAG_STATE` 枚举定义，在客户端仅用于调试/格式化输出。dbf 无记录——纯运行时 tag，值由服务端控制。
