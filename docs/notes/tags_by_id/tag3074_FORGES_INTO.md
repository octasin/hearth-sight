# FORGES_INTO (3074)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 20 records (CARD_TAG 20) | `_query_card_tag.py` → 20 cards
> 🔵 客户端可验证

## 机制

FORGES_INTO 存储一张锻造卡牌在锻造完成后会变成的目标卡牌的数据库 ID（card DB ID）。这是 FORGE 系统"变身"机制的核心——卡牌 A 拥有 FORGES_INTO 指向卡牌 B 的 DB ID，表示锻造后 A 被替换为 B。

消费场景全部在 `HistoryManager` 中：

**CreateForgeTransformedEntity()**（行 129）：通过 GetTag 获取锻造目标卡牌的 DB ID，然后用 `GameUtils.TranslateDbIdToCardId()` 将数字 ID 转换为 card ID 字符串，进而创建一张新的 Entity 实例（用目标卡牌的 EntityDef 标签填充）。这就是锻造后"变身"的实际执行逻辑。

**CreateForgeTransformTile()**（行 1115）：同样读取 FORGES_INTO tag 获取目标 DB ID，验证 card ID 有效后，创建原始实体和目标实体的历史记录 tile——在对局历史中展示"锻造前 → 锻造后"的转换视觉效果。

20 张卡牌在 dbf 中拥有此 tag，值各不相同——每个值都是对应的目标卡牌的 DB ID（非 0/1 布尔）。所有 20 张的 tagValue 都在其他记录的 cardId 中出现（即每张有 FORGES_INTO 的卡牌都指向另一张真实存在的卡牌）。

### 值的来源

dbf 静态配置（CARD_TAG 表）。值是目标卡牌的 DB ID（整数），在卡牌定义中预设了"锻造后变成哪张卡"的映射关系。

### 生命周期

对局开始时随卡牌定义加载。在锻造完成后的历史记录渲染阶段被 `HistoryManager` 读取。写入方未在客户端代码中——值来自 dbf 静态配置，对局中不变化。

## 代码引用

### HistoryManager.cs — `CreateForgeTransformedEntity()`（行：127-143）

```csharp
private global::Entity CreateForgeTransformedEntity(global::Entity entity)
{
    int tag = entity.GetTag(GAME_TAG.FORGES_INTO);
    if (tag == 0)
    {
        return null;
    }
    string text = GameUtils.TranslateDbIdToCardId(tag, false);
    if (string.IsNullOrEmpty(text))
    {
        return null;
    }
    global::Entity entity2 = new global::Entity();
    EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
    entity2.InitCard();
    entity2.ReplaceTags(entityDef.GetTags());
    entity2.LoadCard(text, null, false);
    entity2.SetTag(GAME_TAG.CONTROLLER, entity.GetControllerId());
```

消费代码：GetTag 获取 FORGES_INTO 值（目标卡牌的 DB ID），通过 `TranslateDbIdToCardId` 转换为 card ID 字符串，然后加载对应的 EntityDef 创建新实体——这就是锻造变身的具体实现。

### HistoryManager.cs — `CreateForgeTransformTile()`（行：1109-1129）

```csharp
public void CreateForgeTransformTile(global::Entity originalEntity)
{
    if (originalEntity == null)
    {
        return;
    }
    int tag = originalEntity.GetTag(GAME_TAG.FORGES_INTO);
    if (tag == 0)
    {
        return;
    }
    if (string.IsNullOrEmpty(GameUtils.TranslateDbIdToCardId(tag, false)))
    {
        return;
    }
    global::Entity originalEntity2 = this.CreateFakeEntity(originalEntity);
    HistoryInfo historyInfo = new HistoryInfo();
    historyInfo.SetOriginalEntity(originalEntity2);
    historyInfo.DuplicateEntity(true, true);
    global::Entity originalEntity3 = this.CreateForgeTransformedEntity(originalEntity);
    HistoryInfo historyInfo2 = new HistoryInfo();
```

消费代码：读取 FORGES_INTO 获取目标 DB ID，验证有效性后创建两个历史记录条目——原始实体（锻造前）和转换实体（锻造后），在历史记录中显示"锻造前 → 锻造后"的转换。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGE | 2785 | 锻造关键词——拥有 FORGE 的卡牌才有 FORGES_INTO 映射 |
| FORGED | 3011 | 锻造完成标记——FORGES_INTO 指定目标，FORGED 标记已完成锻造 |

## 值语义

**类型**：引用（card DB ID）

| 值 | 含义 |
|----|------|
| card DB ID（如 100876） | 锻造后的目标卡牌的数据库 ID |
| 0 | 无锻造变身目标——`CreateForgeTransformedEntity` 中 `tag == 0` 时直接返回 null |

## dbf

20 条记录，全部来自 CARD_TAG，每个值是一个卡牌 DB ID（都指向另一张存在的卡牌）。例如 cardId 100875 → tagValue 100876（锻造后变成 cardId 100876）。
