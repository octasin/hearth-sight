# OVERHEAL (2821)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 15 records (CARD_TAG 14 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 14 cards
> 🔵 客户端可验证 — HasTag 存在

## 机制

OVERHEAL 是"过量治疗"(Overheal) 关键词 tag。在 EntityBase 中通过 `HasTag(GAME_TAG.OVERHEAL)` 检查实体是否具有过量治疗能力。

从代码结构看，HasOverheal() 方法与 HasLifesteal()、HasEndOfTurnTrigger() 等方法并列，作为实体属性的快捷查询接口。这表示 OVERHEAL 是一个判定卡牌是否拥有过量治疗关键词的布尔标记。从关键词名称推断：当卡牌 tag 值为 1 时，实体会在治疗超过生命值上限时触发额外效果。具体效果逻辑在服务端，客户端代码中未暴露。

写入方未在客户端代码中。值的设置推测由服务端在卡牌初始化时从 dbf 配置写入（dbf 中 14 条 CARD_TAG 均为 value=1），对局中可能不会动态变化。

### 值的来源

dbf 静态配置写入。CARD_TAG 中 14 条记录均 value=1，10 条标记为 isPowerKeywordTag=1——从字段名推断，这表明此 tag 被 Power 系统识别为关键词 tag，由服务端逻辑驱动效果触发。

### 生命周期

客户端通过 HasTag 读取，用于判定实体属性。写入由服务端控制，对局中 tag 值本身推测不会变化（关键词标记通常固定）。

## 代码引用

### EntityBase.cs — `HasOverheal()`（行：290-293）

```csharp
// Token: 0x06013059 RID: 77913 RVA: 0x0011AFB6 File Offset: 0x001191B6
public bool HasLifesteal()
{
    return this.HasTag(GAME_TAG.LIFESTEAL);
}

// Token: 0x0601305A RID: 77914 RVA: 0x0011AFC3 File Offset: 0x001191C3
public bool HasOverheal()
{
    return this.HasTag(GAME_TAG.OVERHEAL);
}

// Token: 0x0601305B RID: 77915 RVA: 0x0011AFD0 File Offset: 0x001191D0
public bool HasEndOfTurnTrigger()
{
    return this.HasTag(GAME_TAG.END_OF_TURN_TRIGGER);
}
```

HasOverheal() 是实体属性的布尔查询封装，直接调用 HasTag(GAME_TAG.OVERHEAL)。与其他关键词方法（LIFESTEAL、END_OF_TURN_TRIGGER）结构一致，说明此 tag 作为实体属性标记使用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LIFESTEAL | 685 | 相邻的关键词属性方法（HasLifesteal），代码结构一致 |
| END_OF_TURN_TRIGGER | 3744 | 相邻的关键词属性方法（HasEndOfTurnTrigger），代码结构一致 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 卡牌具有过量治疗关键词（CARD_TAG 中所有 14 条记录均为 1） |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 14 | 全部 value=1，4 条 isReferenceTag=1，10 条 isPowerKeywordTag=1 |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_OVERHEAL`，`m_tooltipInitOrder=142000`，`m_refText` 与 `m_text` 共用同一键名 |
