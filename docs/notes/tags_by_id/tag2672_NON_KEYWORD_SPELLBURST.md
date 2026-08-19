# NON_KEYWORD_SPELLBURST (2672)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

NON_KEYWORD_SPELLBURST 为非关键词版本的"法术迸发"（Spellburst）能力提供标记。客户端在 `EntityBase.HasSpellburst()` 中将其与 `SPELLBURST` 并列检查——只要实体有 `SPELLBURST` **或** `NON_KEYWORD_SPELLBURST` 中的任一个 tag，即视为拥有法术迸发能力。

此 tag 的唯一消费点是 `EntityBase.HasSpellburst()`，一个判断实体是否有法术迸发能力的辅助方法。该方法的返回值被 EntityBase 中其他需要知道"此实体是否是法术迸发随从"的代码逻辑使用（具体调用方在 EntityBase 的其他方法中，index 未单独记录）。

从名称推断，`NON_KEYWORD_SPELLBURST` 与 `SPELLBURST` 的区别在于前者没有关键词 UI 渲染（不在卡牌上显示"法术迸发"关键词标签+tooltip），但游戏逻辑层面等价——两者都会触发法术迸发效果。

dbf 无记录（纯运行时或通过其他机制标记）。写入方推测在服务端。

## 代码引用

### EntityBase.cs — HasSpellburst（行: 242-245）

```csharp
public bool HasSpellburst()
{
    return this.HasTag(GAME_TAG.SPELLBURST) || this.HasTag(GAME_TAG.NON_KEYWORD_SPELLBURST);
}
```

唯一的客户端消费代码。HasSpellburst 是判断法术迸发能力的统一入口——同时检查两个 tag，任一存在即为 true。

### GAME_TAG.cs — 枚举定义（行: 1609）

```csharp
NON_KEYWORD_SPELLBURST = 2672,
```

## dbf 数据

无 dbf 记录。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLBURST | 1427 | 同一方法中的并列 tag——HasSpellburst() 同时检查两者，任一存在即视为有法术迸发能力 |

## 值语义

- 类型：布尔（从 `HasTag` 检查存在性推断）
- 值 = 1 或存在此 tag：实体有法术迸发能力（但不显示关键词标签）
- 值 = 0 或无此 tag：无效果
- 写入方推测在服务端
