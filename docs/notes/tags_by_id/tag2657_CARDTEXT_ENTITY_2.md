# CARDTEXT_ENTITY_2 (2657)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🟡 部分可见

## 机制

CARDTEXT_ENTITY_2 是卡牌文本模板系统中 CARDTEXT_ENTITY_* 系列（0-9）的第三个 tag。与 CARDTEXT_ENTITY_0（tag 2655）共享完全相同的代码引用——均出现在 `MultipleEntityNamesCardTextBuilder` 的 `m_referencedTags` 静态数组中。

推测当卡牌文本包含占位符 `{2}` 时，此 tag 的值指向对应的替换实体 ID。客户端渲染卡牌文本时读取该值，将实体名称填入模板。此 tag 在客户端仅以 enum_only 方式出现在静态数组中（无 HasTag/GetTag/SetTag 消费代码），实际读写推测由服务端处理。

## 代码引用

### MultipleEntityNamesCardTextBuilder.cs — 静态标签引用数组（行：121）

参见 CARDTEXT_ENTITY_0（tag 2655）文档——此 tag 与 CARDTEXT_ENTITY_0 共享同一个 `m_referencedTags` 数组声明。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDTEXT_ENTITY_1 | 2656 | 同一数组中的前一个条目，占位符 {1} 对应的 tag |
| CARDTEXT_ENTITY_3 | 2658 | 同一数组中的后一个条目，占位符 {3} 对应的 tag |

## 值语义

**类型**：引用（实体 ID 整数，推测指向游戏中的另一个实体）

dbf 无记录，值由服务端在运行时设置。
