# QUEST_PROGRESS (534)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 7 files, 12 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

QUEST_PROGRESS 是任务/支线任务/目标实体上的一个数值 tag，记录当前任务的完成进度（已完成的触发次数）。与 QUEST_PROGRESS_TOTAL (535) 配对使用：QUEST_PROGRESS 是分子（当前进度），QUEST_PROGRESS_TOTAL 是分母（完成所需总量）。

客户端在多个子系统消费此 tag：

1. **QuestController**（任务进度动画）：在 UpdateQuestUIImpl 中读取 QUEST_PROGRESS，与缓存的 m_questProgressTotal 比较，决定是否触发进度条增长动画。进度达标时触发完成流程（CompleteQuest）。

2. **SideQuestController**（支线任务进度动画）：与 QuestController 类似，在 UpdateQuestUIImpl 中读取，增加 allowQuestComplete 参数控制是否允许在达到总量时触发完成。

3. **Entity.cs Banner 文本**：GetCustomSideQuestBannerText() 用 QUEST_PROGRESS 和 QUEST_PROGRESS_TOTAL 格式化 "X/Y" 进度文本。GetCustomObjectiveBannerText() 读取 QUEST_PROGRESS 判断特殊卡牌（ETC_335）的完成状态（>0 表示至少玩过一个法术），计算剩余进度量（total - progress），以及选择图标（Checkmark vs Xmark）。

4. **QuestProgressUI**：特定卡牌（TLC_229）的 UI 更新中，比较 QUEST_PROGRESS >= QUEST_PROGRESS_TOTAL 判断完成，已完成则清空 banner。

5. **其他**：QuestlineController.RefreshQuestProgressValues() 缓存 progress + total；ObjectiveController 检查 ETC_335 的 progress；EnchantmentBanner 检查 progress 是否为 0 用于 CardChange 视觉效果。

值的写入方未在客户端代码中——由服务端根据任务条件触发更新。

### 值的来源

纯运行时 tag，由服务端在任务进度变化时更新。dbf 无记录。

### 生命周期

- **写入**：服务端在任务实体上持续更新进度值
- **读取**：各 Controller 的 UI 更新循环中读取；Entity.cs 在需要生成 banner 文本时读取
- **对局中变化**：随任务进度持续增长，推测从 0 开始直至达到 QUEST_PROGRESS_TOTAL

## 代码引用

### Entity.cs — Banner 文本生成（行：1646, 1670, 1683, 1706）

```csharp
// GetCustomSideQuestBannerText()
return GameStrings.Format("GLUE_SIDEQUEST_PROGRESS_BANNER", new object[]
{
    base.GetTag(GAME_TAG.QUEST_PROGRESS),
    base.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL)
});

// GetCustomObjectiveBannerText()
if (cardId == "ETC_335")
{
    if (base.GetTag(GAME_TAG.QUEST_PROGRESS) > 0)
        return GameStrings.Format("GLUE_OBJECTIVES_BANNER_SPELL_PLAYED", ...);
    return GameStrings.Format("GLUE_OBJECTIVES_BANNER_NO_SPELL_PLAYED", ...);
}
int num2 = num - base.GetTag(GAME_TAG.QUEST_PROGRESS);  // 剩余进度

// GetCustomObjectiveBannerIcon()
if (base.GetTag(GAME_TAG.QUEST_PROGRESS) > 0)
    return EnchantmentBanner.Icon.Checkmark;
return EnchantmentBanner.Icon.Xmark;
```

**消费方式**：三处使用——进度文本格式化、剩余进度计算、图标选择。

### QuestController.cs — 任务进度 UI（行：102, 213）

```csharp
// UpdateQuestUIImpl()
int num = entity.GetTag(GAME_TAG.QUEST_PROGRESS);
num = Mathf.Min(num, this.m_questProgressTotal);
if (num == this.m_targetQuestProgress) { yield break; }
this.m_targetQuestProgress = num;
// ...progress animation...

// GetEntity()
this.m_currentQuestProgress = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS);
this.m_questProgressTotal = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL);
```

**消费方式**：UpdateQuestUIImpl 中读取驱动进度条动画；GetEntity 初始化时缓存 progress + total。

### QuestProgressUI.cs（行：143）

```csharp
if (entity.GetTag(GAME_TAG.QUEST_PROGRESS) >= entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL))
{
    list.Clear();
}
```

### SideQuestController.cs（行：50, 157）

```csharp
int num = entity.GetTag(GAME_TAG.QUEST_PROGRESS);
// GetEntity():
this.m_currentQuestProgress = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS);
this.m_questProgressTotal = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL);
```

### QuestlineController.cs — `RefreshQuestProgressValues()`（行：204）

```csharp
this.m_actualQuestProgress = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS);
this.m_questProgressTotal = this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL);
```

### ObjectiveController.cs（行：25）

```csharp
if (this.IsEntityValid() && this.m_entity.GetCardId() == "ETC_335" && this.m_entity.GetTag(GAME_TAG.QUEST_PROGRESS) == 0)
{
    this.m_spell.ActivateState(SpellStateType.IDLE);
}
```

### EnchantmentBanner.cs（行：297）

```csharp
if (entity.GetTag(GAME_TAG.QUEST_PROGRESS) == 0)
{
    cardChangeDbfRecord.SetChangeType(CardChange.ChangeType.NERF);
    cardChangeDbfRecord.SetTagId(184);
    list.Add(cardChangeDbfRecord);
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUEST_PROGRESS_TOTAL | 535 | 配对 tag——QUEST_PROGRESS 是分子（当前进度），QUEST_PROGRESS_TOTAL 是分母（完成总量）。在所有消费场景中协同使用 |
| QUEST_CONTRIBUTOR | 541 | 同为 QuestProgressUI 系统中的 tag，标记手牌中作为任务进度贡献者的卡牌 |
| QUEST_HIDE_PROGRESS | — | Entity.cs 中在 banner 生成前检查此 tag，隐藏进度显示 |

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 任务尚未有进度（默认/初始状态） |
| > 0 且 < QUEST_PROGRESS_TOTAL | 任务进行中 |
| >= QUEST_PROGRESS_TOTAL | 任务完成 |

dbf 无记录——纯运行时 tag，值由服务端在任务条件触发时递增。
