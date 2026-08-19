# BACON_IS_HEROPOWER_QUESTREWARD (2706)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 标记一个酒馆战棋任务奖励（BATTLEGROUND_QUEST_REWARD）属于英雄技能（Hero Power）类型的任务奖励，而非普通任务奖励。这是一个布尔型标记，设置在任务奖励卡牌实体上，客户端在两处使用它来区分英雄技能奖励和普通奖励的 UI 表现。

1. **TeammateHeroViewer**：在队友英雄查看器中，用此 tag 判断任务奖励卡牌的定位方式
2. **ZoneBattlegroundQuestReward**：在任务奖励区域中，检查此 tag 是否非零来判断奖励卡牌应放入英雄技能奖励区还是普通奖励区

值的来源：无 dbf 记录，推测由服务端在游戏初始化时根据英雄配置设置到对应的任务奖励实体上。写入方未在客户端代码中。

## 代码引用

### ZoneBattlegroundQuestReward.cs — 区域分类（行：22-27）

```csharp
if (cardType != TAG_CARDTYPE.BATTLEGROUND_QUEST_REWARD)
{
    return false;
}
bool flag = entity.GetTag(GAME_TAG.BACON_IS_HEROPOWER_QUESTREWARD) != 0;
return this.m_isHeroPower == flag;
```

根据此 tag 的值判断任务奖励卡牌是英雄技能类（值非零）还是普通类（值零），与区域自身的类型（`m_isHeroPower`）匹配后决定是否接受该卡牌放入。

### TeammateHeroViewer.cs — 定位判断（行：112）

```csharp
bool flag = actor.GetEntity().GetCardType() == TAG_CARDTYPE.BATTLEGROUND_QUEST_REWARD && actor.GetEntity().HasTag(GAME_TAG.BACON_IS_HEROPOWER_QUESTREWARD);
```

在队友英雄查看器中，综合判断卡牌类型和此 tag 来决定任务奖励卡牌的位置。`flag` 为 true 时，该卡牌被识别为英雄技能任务奖励，位置处理与普通任务奖励不同。

### GAME_TAG.cs — 枚举定义（行：1761）

```csharp
BACON_IS_HEROPOWER_QUESTREWARD = 2706,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_DATABASE_ID | 2713 | 同为任务奖励系统 tag——2713 存储普通任务奖励的数据库 ID，本 tag 区分奖励类型 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED | 2715 | 同为任务奖励系统 tag——2715 标记任务已完成，本 tag 标记任务类型 |

## 值语义

**类型**：布尔（值 0/1）

| 值 | 含义 |
|----|------|
| 0 | 普通任务奖励（默认） |
| 非零 | 英雄技能任务奖励 |

无 CARD_TAG 记录——纯运行时 tag。

## dbf

无 dbf 记录。值由服务端在游戏初始化时根据英雄配置设置，客户端只读。
