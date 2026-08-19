# SCORE_FOOTERID (751)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

SCORE_FOOTERID 是 ScoreScreen 记分板系统的底部栏标签 ID——其值指向 ScoreLabel dbf 记录，用于在对局结束后的记分板底部显示描述性文本。与三栏分数系统（SCORE_LABELID_1/2/3 + SCORE_VALUE_1/2/3 分别显示三个独立分数）不同，SCORE_FOOTERID 是一个独立的底部文本区域，仅显示文本描述，不配对数值。

客户端中的消费代码分布在两处：

1. **GameState.cs**：`HasScoreLabels()` 方法检查 game entity 或友方玩家是否有 SCORE_FOOTERID——这决定了记分板是否可显示。

2. **ScoreScreen.cs**：`UpdateFooterText()` 方法读取 SCORE_FOOTERID → 通过 `GameDbf.ScoreLabel.GetRecord()` 查找对应的文本 → 渲染到底部 UI。

dbf 中无 CARD_TAG 记录（0 条）——此 tag 是纯运行时 tag，值由游戏逻辑在对局中动态设置。

## 代码引用

### GameState.cs — `HasScoreLabels()`（行：1323）

```csharp
// Token: 0x060051B2 RID: 20914 RVA: 0x000AB56E File Offset: 0x000A976E
private bool HasScoreLabels(global::Entity entity)
{
	return entity.HasTag(GAME_TAG.SCORE_LABELID_1) || entity.HasTag(GAME_TAG.SCORE_LABELID_2) || entity.HasTag(GAME_TAG.SCORE_LABELID_3) || entity.HasTag(GAME_TAG.SCORE_FOOTERID);
}
```

判断实体是否有任何分数标签——包括三个主栏和底部栏。任一存在即可触发记分板显示。

### ScoreScreen.cs — `UpdateFooterText()`（行：97）

```csharp
// Token: 0x06004935 RID: 18741 RVA: 0x002957F0 File Offset: 0x002939F0
private void UpdateFooterText()
{
	int num = 0;
	int num2 = -1;
	this.GetLabelAndScore(GAME_TAG.SCORE_FOOTERID, GAME_TAG.SCORE_FOOTERID, out num, out num2);
	if (num <= 0)
	{
		this.m_FooterText.gameObject.SetActive(false);
		return;
	}
	ScoreLabelDbfRecord record = GameDbf.ScoreLabel.GetRecord(num);
	if (record == null)
	{
		Error.AddDevWarning("Error", "ScoreScreen.UpdateFooterText() - There is no ScoreLabel record for id {0}.", new object[]
		{
			num
		});
		return;
	}
	this.m_FooterText.Text = record.Text.GetString();
	this.m_FooterText.gameObject.SetActive(true);
}
```

读取 SCORE_FOOTERID 的值作为 ScoreLabel dbf 记录 ID → 查找文本 → 渲染到 footer。注意 `GetLabelAndScore` 的两个参数都传入 SCORE_FOOTERID——因为 footer 没有配对的数值 tag（与三栏的 label + value 配对不同），第二个 out 参数 `num2` 实际被忽略。若值为 0 则隐藏 footer。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SCORE_LABELID_1 | 450 | 同一 ScoreScreen 系统——左栏分数标签，与 SCORE_FOOTERID 并列检测 |
| SCORE_LABELID_2 | 452 | 同一 ScoreScreen 系统——中栏分数标签 |
| SCORE_LABELID_3 | 454 | 同一 ScoreScreen 系统——右栏分数标签 |
| SCORE_VALUE_1 | 451 | 与 SCORE_LABELID_1 配对——三栏中的值 tag，footer 无对应值 tag |
| SCORE_VALUE_2 | 453 | 与 SCORE_LABELID_2 配对——中栏分值 |
| SCORE_VALUE_3 | 455 | 与 SCORE_LABELID_3 配对——右栏分值 |

## 值语义

**类型**：引用（值为 ScoreLabel dbf 记录 ID）

| 值 | 含义 |
|----|------|
| 0 | 无底部文本——隐藏 footer 区域（默认） |
| N (N > 0) | ScoreLabel dbf 记录 ID——通过 `GameDbf.ScoreLabel.GetRecord(N)` 查找对应文本 |

## dbf 数据

dbf 中无 CARD_TAG 记录——纯运行时 tag。值由服务端或在游戏逻辑初始化时设置，指向 ScoreLabel dbf 表中的文本记录。
