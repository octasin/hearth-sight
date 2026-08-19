# CARDTEXT_ENTITY_9 (2664)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅有 enum_only 引用，无 HasTag/GetTag/SetTag 消费代码

## 机制

CARDTEXT_ENTITY_9 是 CARDTEXT_ENTITY_* 系列（0-9）的一员。这一系列 tag 用于 `MultipleEntityNamesCardTextBuilder`——一种卡牌文本构建器，其卡牌描述模板中包含多个实体名称占位符（如 `$1`、`$2`）。

从代码看，该 tag 的**值**存储一个实体 ID（entity ID）。运行时 `MultipleEntityNamesCardTextBuilder` 读取本 tag 的值作为实体引用，调用 `GameState.Get().GetEntity(tag)` 查找对应实体，将其名称插入卡牌文本的对应占位符位置。如果值为 0 或实体不存在/名称不可用，则显示 `GAMEPLAY_UNKNOWN_CREATED_BY` 字符串。

`m_referencedTags` 数组中共 10 个 tag（ENTITY_0 到 ENTITY_9），全部按统一逻辑处理——遍历数组，用 `entityDef.GetTag()` 取每个 tag 的值，再按值查实体名，填入 `TextUtils.TryFormat()` 的 `$1`、`$2`…占位符。数组索引 `i` 对应模板占位符 `$(i+1)`（ENTITY_0 → $1, ENTITY_9 → $10, 以此类推）。各 ENTITY tag 功能完全相同——仅槽位编号不同，无独立语义差异。

写入方未在客户端代码中；推测值由服务端在卡牌生成时设置。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：545）
```csharp
CARDTEXT_ENTITY_9,
```

### MultipleEntityNamesCardTextBuilder.cs — `m_referencedTags` 数组（行：117-129）
```csharp
private static readonly GAME_TAG[] m_referencedTags = new GAME_TAG[]
{
    GAME_TAG.CARDTEXT_ENTITY_0,
    GAME_TAG.CARDTEXT_ENTITY_1,
    GAME_TAG.CARDTEXT_ENTITY_2,
    GAME_TAG.CARDTEXT_ENTITY_3,
    GAME_TAG.CARDTEXT_ENTITY_4,
    GAME_TAG.CARDTEXT_ENTITY_5,
    GAME_TAG.CARDTEXT_ENTITY_6,
    GAME_TAG.CARDTEXT_ENTITY_7,
    GAME_TAG.CARDTEXT_ENTITY_8,
    GAME_TAG.CARDTEXT_ENTITY_9
};
```

### MultipleEntityNamesCardTextBuilder.cs — `BuildCardTextInHand()`（行：19-51）
```csharp
public override string BuildCardTextInHand(EntityDef entityDef)
{
    if (entityDef == null)
    {
        return "";
    }
    string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
    string[] array = new string[MultipleEntityNamesCardTextBuilder.m_referencedTags.Length];
    string text = GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
    for (int i = 0; i < MultipleEntityNamesCardTextBuilder.m_referencedTags.Length; i++)
    {
        int tag = entityDef.GetTag(MultipleEntityNamesCardTextBuilder.m_referencedTags[i]);
        if (tag == 0)
        {
            array[i] = text;
        }
        else
        {
            Entity entity = GameState.Get().GetEntity(tag);
            if (entity == null || !entity.HasValidDisplayName())
            {
                array[i] = text;
            }
            else
            {
                array[i] = entity.GetName();
            }
        }
    }
    string format = rawCardTextInHand;
    object[] args = array;
    return TextUtils.TryFormat(format, args);
}
```
遍历 `m_referencedTags` 数组，对每个 tag 取值：0 → 填入"未知"字符串；>0 → 按值查找实体并取其名称。结果数组传给 `TextUtils.TryFormat` 填充卡牌文本模板。

### MultipleEntityNamesCardTextBuilder.cs — `OnTagChange()`（行：104-114）
```csharp
public override void OnTagChange(Card card, TagDelta tagChange)
{
    foreach (GAME_TAG game_TAG in MultipleEntityNamesCardTextBuilder.m_referencedTags)
    {
        if (tagChange.tag == (int)game_TAG && card != null && card.GetActor() != null)
        {
            card.GetActor().UpdateTextComponents();
            return;
        }
    }
}
```
当数组中任一 tag 值变化时，触发卡牌文本刷新。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDTEXT_ENTITY_0 | 2655 | 同系列，同一 `m_referencedTags` 数组 |
| CARDTEXT_ENTITY_1 | 2656 | 同上 |
| CARDTEXT_ENTITY_2 | 2657 | 同上 |
| CARDTEXT_ENTITY_3 | 2658 | 同上 |
| CARDTEXT_ENTITY_4 | 2659 | 同上 |
| CARDTEXT_ENTITY_5 | 2660 | 同上 |
| CARDTEXT_ENTITY_6 | 2661 | 同上 |
| CARDTEXT_ENTITY_7 | 2662 | 同上 |
| CARDTEXT_ENTITY_8 | 2663 | 同上 |

## 值语义

**类型**：数值（引用——存储实体 ID）

| 值 | 含义 |
|----|------|
| 0 | 无关联实体，卡牌文本显示"未知"占位符 |
| > 0 | 指向一个实体的 ID，`MultipleEntityNamesCardTextBuilder` 据此查找实体名称填入卡牌文本 |

dbf 无记录——纯运行时 tag。
