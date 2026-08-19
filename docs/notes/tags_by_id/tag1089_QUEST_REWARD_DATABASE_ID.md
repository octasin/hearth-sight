# QUEST_REWARD_DATABASE_ID (1089)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag], 4 files, 6 call sites
> `_query_dbf_tag.py` → 79 records (CARD_TAG.json) | `_query_card_tag.py` → 79 cards

## 机制

QUEST_REWARD_DATABASE_ID 存储任务奖励卡牌的数据库 ID（card DB ID）。任务卡牌（Quest/Questline）不直接在自身的 card ID 中编码奖励是什么，而是通过此 tag 的值指向奖励卡牌在 GameDbf 中的记录。

客户端中有 4 个消费场景：

1. **BGQuestCardTextBuilder**：酒馆战棋任务卡牌的文本构建。读取此 tag 的值作为 DB ID，从 GameDbf 查询奖励卡牌名称，嵌入卡牌描述文本（如"奖励：{奖励名称}"）。
2. **GameUtils**：任务相关卡牌列表构建。通过此 tag 获取奖励卡牌的 NoteMiniGuid，用于关联卡牌引用。
3. **QuestController**：任务 UI 控制器。`GetRewardCardIDFromQuestCardID()` 通过此 tag 获取奖励的 card ID，用于显示奖励卡牌信息。
4. **QuestlineController**：任务线 UI 控制器。逻辑与 QuestController 完全相同——`GetRewardCardIDFromQuestCardID()` 从任务线实体读取此 tag 来获取奖励卡牌。

CARD_TAG 中有 79 条记录，每条记录的 tagValue 就是奖励卡牌的 DB ID（值是 card ID 本身，而非 0/1 布尔）。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 79 条记录，tagValue 即为对应奖励卡牌的数据库 ID。写入方在服务端。

### 生命周期

卡牌的静态属性——对局初始化时由服务端设置，对局中不变。

## 代码引用

### BGQuestCardTextBuilder.cs — `BuildText()` 奖励名称查询（行：38-49）
```csharp
int tag = entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL);
int tag2 = entity.GetTag(GAME_TAG.QUEST_REWARD_DATABASE_ID);
string text = string.Empty;
string text2 = string.Empty;
string text3 = string.Empty;
if (tag2 != 0)
{
    CardDbfRecord record = GameDbf.Card.GetRecord(tag2);
    if (record != null)
    {
        text = record.Name;
    }
```
酒馆战棋任务卡牌使用此 tag 的值（tag2）作为 DB ID 查询 `GameDbf.Card` 获取奖励卡牌名称。`text` 变量即为奖励卡牌的名称，用于拼接卡牌描述。

### GameUtils.cs — 任务奖励关联查询（行：871-878）
```csharp
if (def.IsQuest())
{
    int tag2 = def.GetTag(GAME_TAG.QUEST_REWARD_DATABASE_ID);
    CardDbfRecord record4 = GameDbf.Card.GetRecord(tag2);
    text = ((record4 != null) ? record4.NoteMiniGuid : null);
    if (!string.IsNullOrEmpty(text))
    {
        list.Add(text);
        return list;
    }
}
```
在构建任务相关卡牌列表时，通过此 tag 获取奖励的 NoteMiniGuid，用于关联卡牌引用列表。

### QuestController.cs — `GetRewardCardIDFromQuestCardID()`（行：50-55）
```csharp
int dbId = 53649;
if (ent != null && ent.HasTag(GAME_TAG.QUEST_REWARD_DATABASE_ID))
{
    dbId = ent.GetTag(GAME_TAG.QUEST_REWARD_DATABASE_ID);
}
return GameUtils.TranslateDbIdToCardId(dbId, false);
```
任务 UI 控制器从任务实体读取此 tag，将其值作为奖励卡牌 DB ID，转换为 card ID 字符串。默认值为 53649（推测为非任务卡牌的 fallback card ID）。

### QuestlineController.cs — `GetRewardCardIDFromQuestCardID()`（行：55-60）
```csharp
int dbId = 53649;
if (ent != null && ent.HasTag(GAME_TAG.QUEST_REWARD_DATABASE_ID))
{
    dbId = ent.GetTag(GAME_TAG.QUEST_REWARD_DATABASE_ID);
}
return GameUtils.TranslateDbIdToCardId(dbId, false);
```
与 QuestController 完全一致的逻辑。Questline 的奖励卡牌查询复用同样的模式。

### GAME_TAG.cs — 枚举定义（行：621）
```csharp
QUEST_REWARD_DATABASE_ID = 1089,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUEST_PROGRESS_TOTAL | — | 同上下文：BGQuestCardTextBuilder 中两者在同个方法内读取（相邻的两行 GetTag 调用） |
| BACON_HERO_QUEST_REWARD_DATABASE_ID | 2713 | 相似功能：酒馆战棋英雄任务的奖励 ID tag（GAME_TAG.cs 中相邻定义，行 1763-1765） |
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | 2714 | 相似功能：酒馆战棋英雄技能任务的奖励 ID tag |

## 值语义

**类型**：数值（引用——card DB ID）

| 值 | 含义 |
|----|------|
| 0 | 无奖励——任务实体不关联奖励卡牌 |
| >0 | 奖励卡牌的数据库 ID——通过 `GameDbf.Card.GetRecord(value)` 可查询奖励的完整卡牌数据 |
