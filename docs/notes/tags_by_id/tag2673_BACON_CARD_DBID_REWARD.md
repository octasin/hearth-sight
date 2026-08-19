# BACON_CARD_DBID_REWARD (2673)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 5 records (CARD_TAG.json) | `_query_card_tag.py` → 5 cards
> 🔵 客户端可验证

## 机制

此 tag 标记酒馆战棋（Battlegrounds）中一个任务实体（quest entity）奖励的是特定卡牌。tag 的值是奖励卡牌的 DBF ID（与 `BACON_MINION_TYPE_REWARD` 的 TAG_RACE 枚举值不同——本 tag 直接指向具体卡牌）。

客户端在 `Actor.UpdateDynamicTextFromQuestEntity()` 中消费此 tag：先通过 HasTag 检查任务实体是否标记了此 tag，若是则通过 GetTag 读取 DBF ID，查询 `GameDbf.Card` 获取卡牌名称，最终格式化为卡牌描述文本覆写。

值的来源：dbf 中 5 张卡牌预设了此 tag，每条记录的值是具体奖励卡牌的 DBF ID。SetTag 写入方未在客户端代码中。

## 代码引用

### Actor.cs — `UpdateDynamicTextFromQuestEntity()`（行：3938-3948）

```csharp
if (questEnt.HasTag(GAME_TAG.BACON_CARD_DBID_REWARD))
{
    string text2 = CardTextBuilder.GetDefaultCardTextInHand(this.m_entityDef);
    CardDbfRecord record = GameDbf.Card.GetRecord(questEnt.GetTag(GAME_TAG.BACON_CARD_DBID_REWARD));
    if (record != null)
    {
        string text3 = record.Name;
        text2 = TextUtils.TryFormat(text2, new object[]
        {
            text3
        });
        this.SetCardDefPowerTextOverride(text2);
    }
}
```

读取任务实体上的此 tag，值作为 DBF ID 查询 `GameDbf.Card` 获取卡牌记录，取卡牌名称后格式化为卡牌描述文本。此代码紧随 `BACON_MINION_TYPE_REWARD`（行 3929-3937）的相同模式——两者是同一方法内处理两种不同类型任务奖励的平行逻辑。

### GAME_TAG.cs — 枚举定义（行：1759）

```csharp
BACON_CARD_DBID_REWARD = 2673,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_MINION_TYPE_REWARD | 2571 | 同方法内的平行逻辑——2571 奖励特定种族随从（值为 TAG_RACE），本 tag 奖励特定卡牌（值为 DBF ID）。两者在同一方法中先后检查，处理不同类型的任务奖励 |

## 值语义

**类型**：数值（卡牌 DBF ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无卡牌奖励标记（默认） |
| > 0 | 奖励卡牌的 DBF ID——通过 `GameDbf.Card.GetRecord()` 查询卡牌信息 |

CARD_TAG 中 5 条记录，值为各任务奖励对应的具体卡牌 DBF ID。无 reference tag 或 power keyword tag 标记。

## 生命周期

此 tag 的值为 dbf 静态配置，对局中不变化。客户端在 `UpdateDynamicTextFromQuestEntity()` 中读取并格式化卡牌描述文本，仅用于 UI 展示。

## dbf

CARD_TAG.json 中 5 条记录，来源仅 CARD_TAG 一项。值为设计师配置的奖励卡牌 DBF ID，客户端只读。
