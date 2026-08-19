# BACON_OVERRIDE_COST_COLOR (3777)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 1 records (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_OVERRIDE_COST_COLOR 是酒馆战棋中控制费用数字显示颜色的枚举型 tag。当实体是酒馆饰品（IsBattlegroundTrinket）或被时间扭曲（BACON_TIMEWARPED）时，客户端读取此 tag 的值来决定费用文字颜色，覆盖默认的费用颜色逻辑。

在 Actor 的费用颜色更新方法中，通过 switch 语句处理三种值：
- **0（默认）**：费用显示为白色
- **1**：费用显示为绿色（`UpdateTextColor(1, 0, ...)` 对应 Material.Green）
- **2**：费用显示为黄色（`UpdateTextColor(0, 1, ...)` 对应 Material.Yellow）

此 tag 的 dbf 记录仅出现在 KEYWORD_TEXT.json（非 CARD_TAG.json），说明它是关键词文本描述引用而非直接的卡牌数据配置。

值的写入方未在客户端代码中——推测由服务端根据饰品或时间扭曲效果设置。

### 值的来源

推测由服务端写入。dbf 中仅在 KEYWORD_TEXT.json 有 1 条记录（m_ID=276, m_tagId=3777, m_text="费用为（0）点"）。

### 生命周期

客户端仅读取（GetTag），不写入。推测值在对局中不变——由卡牌/效果确定。

## 代码引用

### Actor.cs — 费用颜色更新方法（行 3603-3614）

```csharp
else if (this.m_entity.IsBattlegroundTrinket() || this.m_entity.HasTag(GAME_TAG.BACON_TIMEWARPED))
{
	switch (this.m_entity.GetTag(GAME_TAG.BACON_OVERRIDE_COST_COLOR))
	{
	case 1:
		this.UpdateTextColor(this.m_costTextMesh, 1, 0, true);
		goto IL_136;
	case 2:
		this.UpdateTextColor(this.m_costTextMesh, 0, 1, true);
		goto IL_136;
	}
	this.UpdateTextColor(this.m_costTextMesh, 0, 0, true);
```

仅当实体满足特定条件（酒馆饰品或被时间扭曲）时才读取此 tag。switch 语句处理三种值：1（绿色）、2（黄色）、其他（白色默认）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TIMEWARPED | 4503 | 同一 if 条件中作为另一个触发此颜色覆写的条件——"酒馆饰品 或 时间扭曲" |
| COST | 48 | 同一代码区域——决定费用显示值本身，颜色覆写改变了费用的视觉呈现 |

## 值语义

**类型**：枚举

| 值 | 含义 |
|----|------|
| 0 | 默认——费用显示白色 |
| 1 | 绿色——推测表示折扣/优惠 |
| 2 | 黄色——推测表示特殊费用 |

## dbf

KEYWORD_TEXT.json 中有 1 条记录：m_ID=276, m_tagId=3777, m_text="费用为（0）点"。此记录用于卡牌描述模板中的费用颜色关键词。无 CARD_TAG 记录——此 tag 的值由服务端运行时确定，非静态卡牌数据。
