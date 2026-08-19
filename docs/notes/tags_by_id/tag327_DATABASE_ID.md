# DATABASE_ID (327)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 2 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

DATABASE_ID 是每个卡牌实体在数据库中的唯一标识符（整数）。与 CardId（字符串，如 "EX1_001"）不同，DATABASE_ID 是数值型主键，用于跨系统检索卡牌的基础属性（名字、原画、职业等）。

此 tag 的值由服务端写入实体，客户端代码中无 SetTag 调用。DATABASE_ID 在两种场景下被读取：

1. **PlayMaker 脚本事件路由**：当 PlayMaker FSM 需要通过 tag 值触发事件时，DATABASE_ID 被特殊处理——不走 `entity.GetTag(GAME_TAG.DATABASE_ID)`，而是调用 `GameUtils.TranslateCardIdToDbId(entity.GetCardId())` 从 CardId 转换得到 DB ID。这意味着 PlayMaker 体系对此 tag 做了硬编码的例外路径。此特殊处理的准确原因客户端代码中未见——推测可能因为 PlayMaker 框架中 entity.GetTag(DATABASE_ID) 在某些卡牌状态下不可靠。

2. **变形来源校验**：在 ZoneMgr 处理随从进入 PLAY 区域时，如果实体有 TRANSFORMED_FROM_CARD tag，会检查其值是否等于 DATABASE_ID。TRANSFORMED_FROM_CARD 记录了实体变形前的来源卡牌 DB ID，DATABASE_ID 是实体当前的卡牌 DB ID。若两者相等，表明该随从变形后仍是同一张卡牌（即"自我变形"——如抉择效果将卡牌替换为自身），此时跳过一段针对特定变形卡牌（DB ID 61187）的特殊处理逻辑。

dbf 无记录——此 tag 是纯运行时 tag，值由服务端根据实体当前对应的卡牌数据动态赋值，不存储在静态卡牌配置中。

### 值的来源

服务端为每个实体分配 DATABASE_ID，值来自卡牌数据库的主键。客户端代码无写入方。推测：实体初次进入对局时初始化为其卡牌对应的 DB ID，变形/进化时更新为新卡牌的 DB ID。

### 生命周期

推测对局开始时由服务端初始化。当实体变形为另一张卡牌时，DATABASE_ID 会更新为新卡牌的 DB ID——ZoneMgr 代码中比较 `TRANSFORMED_FROM_CARD != DATABASE_ID` 的逻辑依赖此行为（若 DATABASE_ID 永不变，则变形后两者的值必然不同，无需比较）。DATABASE_ID 标识的是实体**当前是**哪张卡牌，而非实体**最初是**哪张卡牌。

buff、沉默等不改变卡牌本质的效果推测不改变 DATABASE_ID（未在客户端代码中找到反例）。

## 代码引用

### SendEventBasedOnEntityTagAction.cs — `OnEnter()`（行：43-46）

```csharp
FsmEvent fsmEvent;
if (this.m_tagToCheck == GAME_TAG.DATABASE_ID)
{
    int tagValue = GameUtils.TranslateCardIdToDbId(entity.GetCardId(), false);
    fsmEvent = this.DetermineEventToSend(tagValue);
}
else
{
    fsmEvent = this.DetermineEventToSend(entity.GetTag(this.m_tagToCheck));
}
```

PlayMaker 架构中，当要检查的 tag 是 DATABASE_ID 时，不走常规的 `entity.GetTag()` 路径，而是通过 `GameUtils.TranslateCardIdToDbId()` 从 CardId 字符串反查 DB ID。这是对 DATABASE_ID 的唯一特殊处理——其他 tag 都走 `entity.GetTag()` 通用路径。此特殊路径的原因客户端代码中未明确说明（推测可能是某些场景下 entity.GetTag(DATABASE_ID) 尚未就绪或不可靠）。

### ZoneMgr.cs — 区域变更处理（行：1805）

```csharp
if (destinationZoneTag == TAG_ZONE.PLAY 
    && entity.HasTag(GAME_TAG.TRANSFORMED_FROM_CARD) 
    && entity.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD) != entity.GetTag(GAME_TAG.DATABASE_ID))
{
    int tag = entity.GetTag(GAME_TAG.LAST_AFFECTED_BY);
    global::Entity entity3 = GameState.Get().GetEntity(tag);
    if (entity3 != null && GameUtils.TranslateCardIdToDbId(entity3.GetCardId(), false) == 61187)
    {
        goto IL_12E;
    }
}
```

在随从进入 PLAY 区域的区域变更预测中，此代码通过比较 TRANSFORMED_FROM_CARD 和 DATABASE_ID 来判断变形是否真正改变了卡牌：两者相等说明实体变形后仍是同一张卡牌（自我变形），此时跳过后面对特定卡牌 61187 的特殊处理逻辑。两者不等说明卡牌确实发生了改变，进入特殊处理判断。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TRANSFORMED_FROM_CARD | 818 | ZoneMgr 中将此 tag 的值与 DATABASE_ID 比较，判断是否真正变形 |
| LAST_AFFECTED_BY | 362 | 与 DATABASE_ID 在同一条件分支中使用 |

注：GAME_TAG.cs 中存在多个其他 DATABASE_ID 变体（如 QUEST_REWARD_DATABASE_ID = 1089、COLLECTION_RELATED_CARD_DATABASE_ID = 1452 等），这些是特定用途的子类型 tag，与 DATABASE_ID(327) 作为通用实体标识符的用途不同。

## 值语义

**类型**：数值（卡牌数据库主键）

| 值 | 含义 |
|----|------|
| 正整数 | 卡牌在数据库中的唯一 ID（如 61187 对应某张特定卡牌） |
| 0 | 无效/未设置（推测，客户端代码中未见 0 值检查） |

值域范围客户端代码中未暴露。注意此 tag 与 CardId 字符串（如 "EX1_001"）不同：CardId 是设计 ID，DATABASE_ID 是数据库主键，两者通过 `GameUtils.TranslateCardIdToDbId()` 映射。
