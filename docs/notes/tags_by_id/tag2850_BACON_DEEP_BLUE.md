# BACON_DEEP_BLUE (2850)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_DEEP_BLUE 是酒馆战棋中"深蓝"（Deep Blue）卡牌的乘法加成系数。此 tag 存储 player 级别的乘数——对局中每当玩家触发深蓝效果时此值增加。

客户端唯一消费点在 `BattlegroundsDeepBluesCardTextBuilder.BuildCardText()` 中——该方法是酒馆战棋深蓝卡牌的专属卡牌文本构建器。消费逻辑：

1. 读取卡牌 entityDef 上的 `TAG_SCRIPT_DATA_NUM_1` 和 `TAG_SCRIPT_DATA_NUM_2`（基础数值）
2. 读取 player 实体上的 `BACON_DEEP_BLUE` 值作为乘数
3. 将两个基础值分别乘以 `(1 + BACON_DEEP_BLUE)` 得到实际显示值
4. 格式化到卡牌文本模板中

公式：最终显示值 = 基础值 x (1 + BACON_DEEP_BLUE)。例如 BACON_DEEP_BLUE = 2 时，乘数为 3x。

dbf 无记录——纯运行时 tag。写入方推测在服务端（对局中深蓝效果触发时动态累计），客户端只读。

## 代码引用

### BattlegroundsDeepBluesCardTextBuilder.cs — BuildCardText（行: 43-61）

```csharp
			string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
			Entity entity = this.m_controller;
			if (ZoneMgr.Get() != null && ZoneMgr.Get().IsBattlegroundShoppingPhase())
			{
				entity = GameState.Get().GetLocalSidePlayer();
			}
			int num = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
			int num2 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
			if (entity != null)
			{
				num *= 1 + entity.GetTag(GAME_TAG.BACON_DEEP_BLUE);
				num2 *= 1 + entity.GetTag(GAME_TAG.BACON_DEEP_BLUE);
			}
			return TextUtils.TransformCardText(TextUtils.TryFormat(rawCardTextInHand, new object[]
			{
				num,
				num2
			}), null);
```

基础值（TAG_SCRIPT_DATA_NUM_1/2）乘以 `(1 + BACON_DEEP_BLUE)` 得到显示值。购物阶段使用本地玩家作为 entity（因深蓝效果是玩家级别的）。

### GAME_TAG.cs — 枚举定义（行: 365）

```csharp
		BACON_DEEP_BLUE = 2850,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

无明确关联 tag。此 tag 仅在深蓝卡牌的专属卡牌文本构建器中使用，不与其他 tag 直接交互（TAG_SCRIPT_DATA_NUM_1/2 是卡牌配置值，非 player tag）。

## 值语义

**类型**：整数（乘数 index）

| 值 | 含义 |
|----|------|
| 0 | 无深蓝加成——卡牌文本显示基础值（乘数为 1x） |
| N > 0 | 深蓝效果触发 N 次——卡牌文本显示基础值乘以 (N+1) |

写入方推测在服务端（对局中深蓝效果触发时递增），客户端只读。此 tag 仅在购物阶段作为玩家级 tag 读取用于文本展示。
