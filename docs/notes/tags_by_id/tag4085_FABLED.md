# FABLED (4085)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 13 条记录 (CARD_TAG.json 11 + KEYWORD_TEXT.json 1 + SUBSET_RULE.json 1) | `_query_card_tag.py` → 11 cards
> 🔵 客户端可验证

## 机制

FABLED 是"传说"（Fabled）关键词的标记 tag。拥有此 tag 的卡牌为"传说"品质的起始套牌卡牌——在选择此类卡牌时，会额外向起始套牌中添加 2 张独特卡牌（由游戏字符串确认："Also adds 2 unique cards to your starting deck."）。

客户端消费代码在 `EntityDef.IsFabled()` 中——该属性方法通过 HasTag 同时检查 FABLED 和 FABLED_PLUS，只要卡牌拥有任一 tag 即返回 true，用于客户端 UI 判断（如显示"传说"标签、特殊边框等）。

写入方在客户端代码中未出现——tag 值 1 通过 CARD_TAG dbf 表静态配置在卡牌上。11 条记录值全为 1，其中 10 条为直接 tag（isReferenceTag=0），1 条通过引用间接关联。SUBSET_RULE 中有 1 条记录（ruleType=1），定义子集筛选规则。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2219）
```csharp
FABLED = 4085,
```

### EntityDef.cs — `IsFabled()`（行：259-262）
```csharp
// Token: 0x060130FB RID: 78075 RVA: 0x0011B81E File Offset: 0x00119A1E
public bool IsFabled()
{
	return base.HasTag(GAME_TAG.FABLED) || base.HasTag(GAME_TAG.FABLED_PLUS);
}
```
实体属性判断方法——只要实体拥有 FABLED 或 FABLED_PLUS 任一 tag，即视为"传说"实体。此方法供客户端 UI 层调用（如卡牌展示、套牌编辑界面等场景）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FABLED_PLUS | 4184 | 传说+——IsFabled() 同时检查此 tag；FABLED_PLUS 的卡牌额外添加 9 张独特卡牌（vs 普通 FABLED 的 2 张） |
| IS_FABLED_BUNDLE_CARD | 4445 | 传说捆绑卡牌标记——推测标记作为传说机制额外添加的卡牌，区分于主动选择的传说卡 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不是传说卡牌（默认） |
| 1 | 是传说卡牌——所有 11 条 CARD_TAG 记录均为 1 |

## dbf 数据

CARD_TAG 中 11 条记录，值全为 1。其中 10 条 isReferenceTag=0（直接配置），1 条 isReferenceTag=1（间接引用）。KEYWORD_TEXT 中有 1 条记录（m_ID=356），关键词文本键名 `GLOBAL_KEYWORD_FABLED`，英文 "Fabled"，描述 "Also adds 2 unique cards to your starting deck."。SUBSET_RULE 中有 1 条记录（m_subsetId=19324, ruleType=1），按 FABLED tag 值范围 [1, 1] 筛选子集。
