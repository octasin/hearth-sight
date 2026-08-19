# CARDTEXT_ENTITY_0 (2655)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🟡 部分可见

## 机制

CARDTEXT_ENTITY_0 是卡牌文本模板系统中用于引用关联实体的 tag 之一。它是 CARDTEXT_ENTITY_* 系列（0-9）的第一个，推测在 `MultipleEntityNamesCardTextBuilder` 中驱动卡牌文本模板的占位实体渲染。

当一张卡牌的效果涉及多个关联实体，推测 `{0}` 和 `{1}` 等占位符分别对应 CARDTEXT_ENTITY_0 和 CARDTEXT_ENTITY_1 所指向的实体。客户端在渲染卡牌文本时，推测读取对应 CARDTEXT_ENTITY_N tag 的值（一个实体 ID），将该实体的名称填入模板占位符。

此 tag 在客户端仅以 enum_only 方式出现在静态引用数组中（无 HasTag/GetTag/SetTag 消费代码），实际的 tag 读写推测由服务端和 power 脚本处理。

## 代码引用

### MultipleEntityNamesCardTextBuilder.cs — 静态标签引用数组（行：117-129）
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
`m_referencedTags` 静态数组声明了该 CardTextBuilder 所关注的所有 tag。推测此数组用于驱动卡牌文本的重新构建——当这些 tag 中的任何一个在相关实体上发生变化时，卡牌文本组件重新渲染以反映最新的实体名称。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDTEXT_ENTITY_1 | 2656 | 同一数组中的相邻条目，卡牌文本模板的第二个实体占位符（推测对应 {1}） |
| CARDTEXT_ENTITY_2 | 2657 | 同一数组中的条目，第三个实体占位符（推测对应 {2}） |

## 值语义

**类型**：引用（实体 ID 整数，指向游戏中的另一个实体）

dbf 无记录，值由服务端和 power 脚本在运行时设置。具体值域取决于卡牌效果所涉及的实体数量。
