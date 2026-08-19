# BACON_MINION_TYPE_REWARD (2571)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards
>
> 🔵 客户端可验证（GetTag, HasTag 存在）

## 机制

BACON_MINION_TYPE_REWARD 在酒馆战棋任务奖励系统中标记奖励卡牌的种族类型。当任务实体的奖励是随从类型相关时，此 tag 存储对应的 `TAG_RACE` 值。

客户端在 `Actor.UpdateDynamicTextFromQuestEntity()` 中使用此 tag：首先通过 `HasTag` 判断任务实体是否有此 tag；若有，则用 `GetTag` 读取值，将其强转为 `TAG_RACE` 枚举后传入 `GameStrings.GetRaceNameBattlegrounds()` 获取种族名称，最后格式化为卡牌描述文本。

此 tag 的使用模式与同文件中的 `BACON_CARD_DBID_REWARD`（2673）并列——两者都在同一方法中按类似模式检查，分别处理"奖励是特定种族"和"奖励是特定卡牌"两种情况。

dbf 仅 2 条记录（cardId 92551, 104821，均值为 1）。客户端仅读取此 tag，写入方推测在服务端。

## 代码引用

### Actor.cs — UpdateDynamicTextFromQuestEntity（行: 3923-3937）

```csharp
public void UpdateDynamicTextFromQuestEntity(Entity questEnt)
{
    if (questEnt == null)
    {
        return;
    }
    if (questEnt.HasTag(GAME_TAG.BACON_MINION_TYPE_REWARD))
    {
        string text = CardTextBuilder.GetDefaultCardTextInHand(this.m_entityDef);
        text = TextUtils.TryFormat(text, new object[]
        {
            GameStrings.GetRaceNameBattlegrounds(
                (TAG_RACE)questEnt.GetTag(GAME_TAG.BACON_MINION_TYPE_REWARD))
        });
        this.SetCardDefPowerTextOverride(text);
    }
    if (questEnt.HasTag(GAME_TAG.BACON_CARD_DBID_REWARD))
    {
        // ... 类似模式，使用特定卡牌 ID 格式化文本
    }
}
```

此方法将 BACON_MINION_TYPE_REWARD 的值解释为 `TAG_RACE` 枚举，获取酒馆战棋种族名称后格式化到卡牌描述中。

### GAME_TAG.cs — 枚举定义（行: 1757）

```csharp
BACON_MINION_TYPE_REWARD = 2571,
BACON_CARD_DBID_REWARD = 2673,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | 全部值为 1（TAG_RACE 枚举值），isReferenceTag: 0 |

仅 2 条 CARD_TAG 记录（cardId 92551, 104821）。值类型为 `TAG_RACE` 枚举值。全量来自 CARD_TAG。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_CARD_DBID_REWARD | 2673 | 同一方法中的并列检查——处理"奖励是特定卡牌"的格式化逻辑 |

## 值语义

- 类型：TAG_RACE 枚举（从代码 `(TAG_RACE)questEnt.GetTag(...)` 强转推断）
- dbf 中 2 条记录值均为 1——TAG_RACE 枚举值，具体对应哪个种族需查 TAG_RACE 枚举定义确认（客户端代码通过 `GameStrings.GetRaceNameBattlegrounds()` 自动解析为种族名称文本）
- 写入方推测在服务端，客户端只读
