# MINI (3319)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 22 records (CARD_TAG.json 20 + KEYWORD_TEXT.json 1 + SUBSET_RULE.json 1) | `_query_card_tag.py` -> 20 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记带有 Mini（微缩）关键字的卡牌。Mini 是炉石的一个关键字：带有 Mini 的随从会生成一张微缩复制（1 费 1/1 的具体数值和生成机制均从名称和游戏机制推断，客户端代码仅展示动画选择逻辑）。

客户端唯一消费点在 `TwinspellHoldSpell.GetCorrectHoldSpell()`：判断子卡牌（随从/法术生成的"第二张"）是否带有 MINI 或 GIGANTIC tag，从而选择正确的 pending spell 类型。如果子卡牌有 MINI -> 使用 `MINIATURIZE_PENDING` spell；有 GIGANTIC -> `GIGANTIFY_PENDING`；否则默认 `TWINSPELLPENDING`。

此方法名为 `GetCorrectHoldSpell`，暗示 MINI 机制与 Twinspell（双生法术）共享相同的手牌"持有"视觉框架——生成的法术/随从副本在手中以一个 pending 状态显示。MINI 的视觉处理使用 Miniaturize 动画而非 Twinspell 动画。

注意与 `MINIATURIZE`（3318）的区别：MINI 是子卡牌本身的布尔标签，MINIATURIZE 是原始实体的行为标记，在 `m_originalSpellEntity` 分支中读取。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——20 张卡牌带有此 tag，值均为 1（布尔）。另有 KEYWORD_TEXT 记录定义了 GLOBAL_KEYWORD_MINI 文本映射，SUBSET_RULE 将其加入子集规则。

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

根据子卡牌的 tag 选择对应的 hold spell 动画类型。childCard（子卡牌）分支检查 MINI/GIGANTIC，m_originalSpellEntity（原始实体）分支检查 MINIATURIZE/GIGANTIFY。两个分支独立——前者判断子卡牌类型，后者判断原始实体的行为标记。

### GAME_TAG.cs — 枚举定义（行：2119）

```csharp
MINI,
```

（紧随 MINIATURIZE = 3318，隐式赋值为 3319。）

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MINIATURIZE | 3318 | 同一方法不同分支——原始实体的 Miniaturize 行为标记。GAME_TAG.cs 行 2117 |
| GIGANTIC | 3400 | 同代码块中并列的姐妹关键字——Gigantify（巨型化），与 Mini 对称。GAME_TAG.cs 行 2135 |
| GIGANTIFY | 3399 | 同一方法 m_originalSpellEntity 分支中读取——原始实体的 Gigantify 行为标记。GAME_TAG.cs 行 2133 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 Mini 卡牌 |
| 1 | Mini 卡牌——在手中生成微缩复制 |

### dbf 记录

20 张卡牌在 CARD_TAG 中配置此 tag，值均为 1。1 条 KEYWORD_TEXT 记录（m_ID=295, GLOBAL_KEYWORD_MINI）定义关键词文本。1 条 SUBSET_RULE。1 张卡牌的 isReferenceTag=1（引用 tag）。
