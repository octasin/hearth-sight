# DECK_RULE_MOD_DECK_SIZE (997)

> **Tier 1** | `_query_tag_index.py` -- in_index: true, ref_types: [GetTag, HasTag], 6 files, 13 call sites
> `_query_dbf_tag.py` -- 7 records (CARD_TAG 7) | `_query_card_tag.py` -- 7 cards
> 🔵 客户端可验证（GetTag + HasTag 存在）

## 机制

DECK_RULE_MOD_DECK_SIZE 是一个卡牌上的数值 tag，用于修改卡组构筑时的合法卡组大小。当一张卡牌带有此 tag 时，它在卡组中会替代默认的 30 张上限——tag 的值即为该卡组的最小和最大卡牌数量。

消费场景分布在卡组编辑器、卡组验证规则和 collection 管理器中：

1. **DeckRule_DeckSize**（核心）：遍历卡组中的每张卡，如果某卡有 `DECK_RULE_MOD_DECK_SIZE`，则将该值设为卡组大小验证的 min/max，替代默认值。
2. **DeckRuleset**：在计算卡组大小时，检查正在添加的卡牌是否有此 tag，如果有则用 tag 值替换 30 作为上限。
3. **CollectionDeck / CollectionDeckTray / CollectionManager**：在卡组列表 UI 中读取此 tag 判断卡组显示大小。
4. **DeckMaker**：在自动组卡时读取此 tag 确定目标卡组大小。

### 值的来源

dbf 静态配置——CARD_TAG 中有 7 条记录。已知值：1（3 张卡）、31（1 张卡）、40（3 张卡）。值 1 的语义为"不修改默认大小"，31 和 40 直接将卡组大小上限设为对应值。

### 生命周期

- **写入**：由设计师在卡牌数据中静态配置（dbf CARD_TAG）
- **读取**：卡组编辑器中每次验证卡组合法性时读取；UI 中显示卡组容量时读取
- **对局中**：此 tag 仅影响构筑阶段，对局中不参与游戏逻辑

## 代码引用

### DeckRule_DeckSize.cs — 卡组大小验证（行：53）

```csharp
int num3 = this.m_maxValue;
foreach (CollectionDeckSlot collectionDeckSlot in deck.GetSlots())
{
    EntityDef entityDef = DefLoader.Get().GetEntityDef(collectionDeckSlot.CardID);
    if (entityDef.HasTag(GAME_TAG.DECK_RULE_MOD_DECK_SIZE))
    {
        num3 = entityDef.GetTag(GAME_TAG.DECK_RULE_MOD_DECK_SIZE);
        num2 = num3;
        break;
    }
}
```

核心消费逻辑：遍历卡组找第一张有 DECK_RULE_MOD_DECK_SIZE 的卡，用其值覆盖 max/min 验证参数。使用 `break` 表示仅第一张生效——多张同名卡不会叠加。

### DeckRuleset.cs — 添加卡牌时动态计算（行：373）

```csharp
int num = this.GetDeckSize(deck);
if (num < 30) { return num; }
if (cardBeingAdded != null && cardBeingAdded.HasTag(GAME_TAG.DECK_RULE_MOD_DECK_SIZE))
{
    num = cardBeingAdded.GetTag(GAME_TAG.DECK_RULE_MOD_DECK_SIZE);
}
```

在添加卡牌时动态调整卡组大小上限：先获取默认大小（通常 30），如果正在添加的卡有 DECK_RULE_MOD_DECK_SIZE 则替换上限。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DECK_RULE_COUNT_AS_COPY_OF_CARD_ID | 996 | 枚举定义中相邻，同为 deck rule 系列 tag，控制卡组构筑规则 |

## 值语义

**类型**：数值（卡组大小）

| 值 | 含义 | 记录数 |
|----|------|--------|
| 1 | 推测为不修改默认卡组大小（30）——代码中未见对此值的特殊处理，设置为 1 的卡可能实际不改变上限 | 3 |
| 31 | 卡组大小为 31 | 1 |
| 40 | 卡组大小为 40 | 3 |

dbf CARD_TAG 中 7 条记录，覆盖 7 张不同的卡牌。值分布显示该 tag 主要用于将卡组上限提升到 40（如 Prince Renathal 等效果）。
