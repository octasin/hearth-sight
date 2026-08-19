> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 967 records (CARD_TAG 967) | `_query_card_tag.py` → 967 cards
> 🔵 客户端可验证

# COLLECTION_RELATED_CARD_DATABASE_ID (1452)

## 机制

这是一个引用型 tag，标记一张卡牌的"收藏相关卡牌"的数据库 ID。当一张卡牌在收藏界面中需要关联显示另一张卡牌的信息时（如 mini 版本指向原版、衍生卡指向来源卡），此 tag 存储目标卡牌的 card ID。

客户端代码中，`GameUtils` 的一个方法读取卡牌的定义（EntityDef），通过 `GetTag(COLLECTION_RELATED_CARD_DATABASE_ID)` 获取关联卡牌 ID，然后在 CardDbf 中查找该 ID 对应的记录，提取其 `NoteMiniGuid` 字段用于 mini-set 笔记显示。

从名称和值分布推断，此 tag 主要用于以下关联场景：
- **Mini 版本关联**：主题迷你包的卡牌标记其标准版本的 card ID（如 LoR 主题卡关联原版）
- **衍生卡关联**：衍生物/Token 卡关联其生成来源卡
- **异画卡关联**：异画（Signature/Golden）版本关联其普通版本

967 张卡牌使用此 tag，值均为其他卡牌的 card ID（整数），各值分布不均（从 1 张到 27 张卡牌指向同一目标）。

### 值的来源

值来自 dbf 静态数据（CARD_TAG.json，967 条记录）。客户端仅读取（GetTag），不写入。

### 生命周期

在卡牌定义加载时从 dbf 读取，对局/收藏界面中不变。为纯静态 tag。

## 代码引用

### GameUtils.cs — mini-set 笔记获取（行：852）
```csharp
int tag = def.GetTag(GAME_TAG.COLLECTION_RELATED_CARD_DATABASE_ID);
CardDbfRecord record3 = GameDbf.Card.GetRecord(tag);
text = ((record3 != null) ? record3.NoteMiniGuid : null);
if (!string.IsNullOrEmpty(text))
{
    list.Add(text);
    return list;
}
```
读取卡牌 EntityDef 的 COLLECTION_RELATED_CARD_DATABASE_ID tag，用其值作为 key 在 CardDbf 中查找关联卡牌的记录，提取 NoteMiniGuid 字段。这用于在收藏界面显示特定卡牌的 mini-set 笔记文本。

## 关联 tag

无明确关联 tag。此 tag 在客户端代码中作为独立的数据引用链路使用。

## 值语义

**类型**：数值（卡牌 database ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无关联卡牌 |
| N (>0) | 关联卡牌的 database ID（指向 CardDbf 中的另一条卡牌记录） |

值语义基于代码行为推断——tag 值被直接用作 `GameDbf.Card.GetRecord(tag)` 的查询参数，因此值应为有效的卡牌 database ID。

## dbf

CARD_TAG 中 967 条记录，每条记录的值指向另一张卡牌的 card ID。值域包含 480+ 个不同的目标 ID，分布从 1 到 27 张卡牌指向同一目标。最常见的关联目标（27 张卡牌指向）值为 1652。
