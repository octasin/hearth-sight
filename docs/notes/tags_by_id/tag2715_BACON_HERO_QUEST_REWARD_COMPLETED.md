# BACON_HERO_QUEST_REWARD_COMPLETED (2715)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 标记酒馆战棋英雄的任务奖励是否已完成。设置在英雄实体（Hero Entity）上，值为布尔（0 = 未完成，非零 = 已完成）。

客户端在 `PlayerLeaderboardPlayerOverlay.UpdateBGQuestRewards()` 中读取此 tag，结合 `BattlegroundsAllowQuests()` 来判断是否显示已完成状态。在 `UpdateHeroPower()` 中也有读取（行 179），但返回值未被使用——可能用于触发内部缓存刷新或作为其他逻辑的隐式依赖。

值的来源：推测由服务端在任务完成时动态设置到 Hero Entity 上。无 dbf 记录。写入方未在客户端代码中。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `UpdateBGQuestRewards()`（行：218）

```csharp
bool flag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_COMPLETED) != 0;
```

读取此 tag 判断任务是否已完成。`flag` 在后续逻辑中用于控制已完成状态下的 UI 显示。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateHeroPower()`（行：179）

```csharp
this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_COMPLETED);
```

读取此 tag 但返回值未被赋值——调用可能用于触发 GetTag 的内部缓存机制，或其返回值通过其他代码路径间接使用。此调用的具体目的不明确。

### GAME_TAG.cs — 枚举定义（行：1767）

```csharp
BACON_HERO_QUEST_REWARD_COMPLETED,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_DATABASE_ID | 2713 | 同系统 tag——2713 存储奖励数据库 ID（是否存在奖励），本 tag 标记该奖励是否已完成 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | 2714 | 同系统 tag——2714 存储英雄技能奖励的数据库 ID，本 tag 的完成状态对两者都适用 |

## 值语义

**类型**：布尔（值 0/1）

| 值 | 含义 |
|----|------|
| 0 | 任务奖励未完成（默认） |
| 非零 | 任务奖励已完成 |

无 CARD_TAG 记录——纯运行时 tag。

## 生命周期

此 tag 推测在游戏初始化时为 0（未完成），当英雄完成任务条件后由服务端设置为非零值（已完成）。对局中值可能从 0 变为 1（完成任务），但不太可能从 1 变回 0（完成不可逆）——这一推断基于名称语义，具体行为未在客户端代码中暴露。

## dbf

无 dbf 记录——纯运行时 tag。值由服务端在对局中根据任务进度动态更新，客户端只读。
