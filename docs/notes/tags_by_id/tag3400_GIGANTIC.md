# GIGANTIC (3400)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 6 records (CARD_TAG.json 5 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` -> 5 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记带有 Gigantic（巨型化）关键字的卡牌。Gigantic 是 MINI 的对称关键字——从名称和游戏机制推断：带有 Gigantic 的随从生成一个费用和身材更高的巨型版本（Mini 生成更小的 1/1 复制）。

客户端唯一消费点在 `TwinspellHoldSpell.GetCorrectHoldSpell()`：与 MINI 在同一 if-else 链中，判断子卡牌是否带有 GIGANTIC tag，从而选择 `GIGANTIFY_PENDING` spell 类型作为手牌"持有"动画。

此方法与 MINI 共享——`GetCorrectHoldSpell` 中 childCard 分支按优先级 MINI -> GIGANTIC -> 默认 TWINSPELLPENDING。当子卡牌同样带有 MINI 和 GIGANTIC 时，MINI 优先（先检查）。

与 `GIGANTIFY`（3399）的区别：GIGANTIC 是子卡牌的布尔标签（在 childCard 分支读取），GIGANTIFY 是原始实体的行为标记（在 m_originalSpellEntity 分支读取），两者作用于不同实体。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——5 张卡牌带有此 tag，值均为 1（布尔）。另有 KEYWORD_TEXT 记录（m_ID=302）定义了 GLOBAL_KEYWORD_GIGANTIC 文本映射。

### 生命周期

卡牌在 dbf 中静态配置，对局中不变化。客户端在渲染手牌"持有"视觉时读取。

## 代码引用

### TwinspellHoldSpell.cs — `GetCorrectHoldSpell()`（行：32-66）

```csharp
private SpellType GetCorrectHoldSpell(EntityDef childCard)
{
    SpellType result = SpellType.TWINSPELLPENDING;
    if (childCard != null)
    {
        if (childCard.HasTag(GAME_TAG.MINI))
        {
            result = SpellType.MINIATURIZE_PENDING;
        }
        else if (childCard.HasTag(GAME_TAG.GIGANTIC))
        {
            result = SpellType.GIGANTIFY_PENDING;
        }
        else
        {
            result = SpellType.TWINSPELLPENDING;
        }
    }
    else if (this.m_originalSpellEntity != null)
    {
        if (this.m_originalSpellEntity.HasTag(GAME_TAG.MINIATURIZE))
        {
            result = SpellType.MINIATURIZE_PENDING;
        }
        else if (this.m_originalSpellEntity.HasTag(GAME_TAG.GIGANTIFY))
        {
            result = SpellType.GIGANTIFY_PENDING;
        }
        else
        {
            result = SpellType.TWINSPELLPENDING;
        }
    }
    return result;
}
```

GIGANTIC 在 childCard 分支中作为 MINI 之后的第二个检查条件。若子卡牌有 MINI，MINIATURIZE_PENDING 优先；否则检查 GIGANTIC。childCard 分支检查子卡牌的标签，m_originalSpellEntity 分支检查原始实体的标签——GIGANTIC 属于前者。

### GAME_TAG.cs — 枚举定义（行：2135）

```csharp
GIGANTIC,
```

（紧随 GIGANTIFY = 3399，隐式赋值为 3400。）

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MINI | 3319 | 同代码块中优先级更高的姐妹关键字——Mini（微缩），先于 GIGANTIC 检查。GAME_TAG.cs 行 2119 |
| GIGANTIFY | 3399 | 同一方法 m_originalSpellEntity 分支中读取——原始实体的 Gigantify 行为标记（与 GIGANTIC 分别作用不同实体）。GAME_TAG.cs 行 2133 |
| MINIATURIZE | 3318 | 对称的关键字行为标记——原始实体的 Miniaturize 标记。GAME_TAG.cs 行 2117 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 Gigantic 卡牌 |
| 1 | Gigantic 卡牌——触发 Gigantify pending 动画 |

### dbf 记录

5 张卡牌在 CARD_TAG 中配置此 tag，值均为 1。1 条 KEYWORD_TEXT 记录（m_ID=302, GLOBAL_KEYWORD_GIGANTIC）定义关键词文本。
