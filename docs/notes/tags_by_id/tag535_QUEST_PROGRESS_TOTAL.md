# QUEST_PROGRESS_TOTAL (535)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 7 files, 9 call sites
> `_query_dbf_tag.py` → 164 records (CARD_TAG) | `_query_card_tag.py` → 164 cards
> 🔵 客户端可验证

## 机制

QUEST_PROGRESS_TOTAL 是任务/支线任务/目标实体上的一个数值 tag，记录完成任务所需的触发总次数。与 QUEST_PROGRESS (534) 配对使用：QUEST_PROGRESS 是分子（当前进度），QUEST_PROGRESS_TOTAL 是分母（完成所需总量）。

客户端在多个子系统消费此 tag，始终与 QUEST_PROGRESS 一起读取：

1. **QuestController / SideQuestController**（任务进度动画）：在 GetEntity() 初始化时缓存 QUEST_PROGRESS_TOTAL，用于进度条动画的终点值判断。UpdateQuestUIImpl 中用 `Mathf.Min(progress, total)` 确保进度不超总量。

2. **Entity.cs Banner 文本**：GetCustomSideQuestBannerText() 用 QUEST_PROGRESS / QUEST_PROGRESS_TOTAL 格式化 "X/Y" 文本。GetCustomObjectiveBannerText() 用 total 计算剩余进度（`total - progress`）。

3. **QuestProgressUI**：比较 `QUEST_PROGRESS >= QUEST_PROGRESS_TOTAL` 判断任务是否完成。

4. **CardTextBuilder**：BGQuestCardTextBuilder 和 ReferenceScriptDataNumCardRaceCardTextBuilder 读取此 tag 构建卡牌描述文本（用 total 值替换文本模板中的占位符）。

### 值的来源

此 tag 的值来自卡牌数据（CARD_TAG）。164 张卡牌在 CARD_TAG.json 中预设了 QUEST_PROGRESS_TOTAL 值，作为卡牌模板的静态属性。这与 QUEST_PROGRESS (534) 不同——后者是运行时计数器，前者是静态配置。

### 生命周期

- **写入**：卡牌数据中静态预设（CARD_TAG），对局中不变化
- **读取**：各 Controller 初始化时读取；Entity.cs 生成 banner 文本时读取；CardTextBuilder 构建卡牌描述时读取
- **对局中变化**：不变化——是卡牌模板常量，不是运行时计数器

## 代码引用

### QuestController.cs — 任务进度 UI（行：214）

```csharp
// GetEntity()
this.m_currentQuestProgress = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS);
this.m_questProgressTotal = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL);
```

### SideQuestController.cs — 支线任务进度（行：158）

```csharp
this.m_currentQuestProgress = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS);
this.m_questProgressTotal = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL);
```

### QuestlineController.cs — `RefreshQuestProgressValues()`（行：205）

```csharp
this.m_actualQuestProgress = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS);
this.m_questProgressTotal = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL);
```

### Entity.cs — Banner 文本（行：1647, 1655）

```csharp
// GetCustomSideQuestBannerText()
base.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL)  // 分母

// GetCustomObjectiveBannerText()
int num = base.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL);
int num2 = num - base.GetTag(GAME_TAG.QUEST_PROGRESS);  // 剩余进度
```

### QuestProgressUI.cs（行：143）

```csharp
if (entity.GetTag(GAME_TAG.QUEST_PROGRESS) >= entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL))
{
    list.Clear();
}
```

### BGQuestCardTextBuilder.cs（行：38）

读取 QUEST_PROGRESS_TOTAL 用于 Battlegrounds 任务卡牌文本构建。

### ReferenceScriptDataNumCardRaceCardTextBuilder.cs（行：25, 43）

读取 QUEST_PROGRESS_TOTAL 用于卡牌文本中数字占位符的替换。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUEST_PROGRESS | 534 | 配对 tag——QUEST_PROGRESS_TOTAL 是分母（完成总量），QUEST_PROGRESS 是分子（当前进度）。所有消费场景中两者协同读取 |
| QUEST_CONTRIBUTOR | 541 | 同为 QuestProgressUI 系统中的 tag |

## 值语义

**类型**：数值（计数器上限，静态配置）

164 张卡牌在 CARD_TAG.json 中有预设值。值分布（来自 `_query_card_tag.py --ref-stats`）：

| 值 | 卡牌数 |
|----|--------|
| 1 | 17 |
| 2 | 21 |
| 3 | 54 |
| 4 | 15 |
| 5 | 9 |
| 6 | 12 |
| 7 | 5 |
| 8 | 5 |
| 10 | 4 |
| 12 | 4 |
| 20 | 3 |
| 15 | 3 |
| 17 | 2 |
| 999 | 2（推测为占位符/无效值） |
| 其他 (9, 11, 14, 16, 23, 25, 27, 28) | 各 1 |

最常见的值为 3（54 张卡牌），说明多数任务需要 3 次触发完成。值 999 仅 2 张卡牌，从名称推断可能为"无上限"或调试占位值。

所有记录 `isReferenceTag: 0`——此 tag 的值直接是进度数字，不引用其他 tag。

dbf 记录来源：仅 CARD_TAG.json（164 条）。
