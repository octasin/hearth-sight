# FABLED_PLUS (4184)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call site
> `_query_dbf_tag.py` → 3 records (CARD_TAG.json + KEYWORD_TEXT.json + SUBSET_RULE.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

此 tag 是 Fabled (4085) 的升级变体，标记一张卡为"Fabled+"。在 `EntityDef.IsFabled()` 方法中，FABLED 和 FABLED_PLUS 被视为等效——拥有任一 tag 即返回 true。

客户端仅通过此 tag 进行实体分类（`IsFabled()`），不直接控制任何特殊游戏行为。Fabled+ 作为关键词，其文本通过 KEYWORD_TEXT.json 定义（`GLOBAL_KEYWORD_FABLEDPLUS`），SUBSET_RULE.json 中存在子集规则用于卡牌搜索/分类。

## 代码引用

### EntityDef.cs — `IsFabled()`（行：261）

```csharp
public bool IsFabled()
{
	return base.HasTag(GAME_TAG.FABLED) || base.HasTag(GAME_TAG.FABLED_PLUS);
}
```

`FABLED_PLUS` 与 `FABLED` 在分类逻辑中完全等价——都是"Fabled 族"成员。在客户端代码中，对 Fabled 的判断统一走 `IsFabled()` 方法，因此 FABLED_PLUS 也继承了 Fabled 相关的所有客户端行为（如 Fabled 相关的视觉特效、UI 显示等）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FABLED | 4085 | 基础版本——`IsFabled()` 将两者视为等价。推测 `FABLED_PLUS` 是强化版（可能对应 Stronger Fabled 效果），但客户端不区分两者的行为差异 |

## 值语义

**类型**：布尔（标记存在性）

| 值 | 含义 |
|----|------|
| 不存在或 0 | 非 Fabled+ |
| 1 | 标记为 Fabled+——`IsFabled()` 返回 true |

## dbf

共 3 条记录：
- CARD_TAG.json：1 条（cardId 119432，值 = 1）。仅 1 张卡拥有此 tag
- KEYWORD_TEXT.json：1 条（m_ID=357），关键词名 `GLOBAL_KEYWORD_FABLEDPLUS`，注释名 "Fabled+"
- SUBSET_RULE.json：1 条（m_ID=187983），子集 ID 19324，规则类型 1，用于按此 tag 筛选卡牌
