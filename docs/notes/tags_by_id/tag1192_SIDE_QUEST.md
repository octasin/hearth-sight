> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 18 records (CARD_TAG 17 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 17 cards
> 🔵 客户端可验证

# SIDE_QUEST (1192)

## 机制

SIDE_QUEST 是一个布尔型 tag，标记一张卡牌为"支线任务"类型。支线任务是《炉石传说》中的一种任务变体——与主线任务（QUEST/QUESTLINE）类似，但通常进度要求较少、奖励较轻。

客户端代码中，此 tag 用于两个目的：
1. **Actor 资源选择**：在 SECRET 区域中，根据卡牌的具体子类型（QUEST / SIDE_QUEST / QUESTLINE / SIGIL / OBJECTIVE / PUZZLE / RULEBOOK）选择不同的视觉资源。
2. **实体类型判断**：`EntityBase.IsSideQuest()` 方法封装了对 SIDE_QUEST tag 的检查，供其余客户端逻辑使用。

此 tag 的值由服务端在卡牌定义中设置（dbf 中 17 张卡牌标记为支线任务）。客户端仅读取，不对该 tag 进行写入。写入方由服务端控制，客户端未暴露写入逻辑。

### 值的来源

值来自 dbf 静态数据（CARD_TAG.json），由服务端下发到客户端实体。所有 17 条记录的值均为 1（布尔 true）。

### 生命周期

在对局开始时随实体创建而设置，对局期间不变。客户端代码中未发现任何 `SetTag(SIDE_QUEST, ...)` 调用，因此推测值在对局过程中是静态的。

## 代码引用

### ActorNames.cs — `GetHandActor()` 或其调用方（行：128）
```csharp
case TAG_ZONE.SECRET:
{
    bool flag2 = entityBase.HasTag(GAME_TAG.QUEST);
    bool flag3 = entityBase.HasTag(GAME_TAG.SIDE_QUEST);
    bool flag4 = entityBase.HasTag(GAME_TAG.QUESTLINE);
    bool flag5 = entityBase.HasTag(GAME_TAG.SIGIL);
    bool flag6 = entityBase.HasTag(GAME_TAG.OBJECTIVE);
    bool flag7 = entityBase.HasTag(GAME_TAG.PUZZLE);
    TAG_PUZZLE_TYPE puzzleType = entityBase.GetPuzzleType();
    bool flag8 = entityBase.HasTag(GAME_TAG.RULEBOOK);
    if (entityBase != null && entityBase.IsBobQuest())
    {
        return "Card_Play_Bacon_Bob_Quest.prefab:b179261da0ff34e4390103a43c4d46dc";
```
在 SECRET 区域的 Actor 选择逻辑中，SIDE_QUEST 与其他任务/秘密类 tag 一起被检查，用于决定使用哪个视觉预制件。

### EntityBase.cs — `IsSideQuest()`（行：624）
```csharp
public bool IsSideQuest()
{
    return this.HasTag(GAME_TAG.SIDE_QUEST) && !this.IsBaconSpell();
}
```
`IsSideQuest()` 是一个便捷方法，封装了 SIDE_QUEST tag 的检查，同时排除酒馆法术（BaconSpell）的干扰。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUEST | 377 | 同为任务类卡牌类型，在 ActorNames 同一 switch 分支中并列检查 |
| QUESTLINE | 1422 | 同为任务类卡牌类型 |
| SIGIL | 1449 | 同为秘密区域卡牌子类型 |
| OBJECTIVE | 1455 | 同为秘密区域卡牌子类型 |
| PUZZLE | 1645 | 同为秘密区域卡牌子类型 |
| RULEBOOK | 1784 | 同为秘密区域卡牌子类型 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非支线任务 |
| 1 | 此卡牌为支线任务 |

## dbf

CARD_TAG 中有 17 条记录（17 张不同卡牌），值全部为 1。KEYWORD_TEXT 中有一条记录（m_ID=89, m_name=GLOBAL_KEYWORD_SIDEQUEST），关联此 tag 的关键词文本本地化。
