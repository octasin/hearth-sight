# SUPPRESS_ALT_CARD_TEXT_FOR_OPPONENT (4300)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: HasTag, 1 files, 1 call sites | depth: standard
> `_classify.py` → dbf: 1 records (CARD_TAG) | card_tag: 1 cards
> dbf_richness: normal

## 机制

此 tag 控制卡牌的备用文本（alternate card text）是否对对手隐藏。当一张卡牌通过 `USE_ALTERNATE_CARD_TEXT` 启用了备用文本，且同时带有 `SUPPRESS_ALT_CARD_TEXT_FOR_OPPONENT` 时，对手视角将看不到该备用文本——仅卡牌的控制者可见。

具体逻辑在 `CardTextBuilder.GetAltTextIndex()` 中：如果实体有此 tag 且当前玩家不是实体的控制者，备用文本索引返回 0（即使用默认文本）。此外在 Mulligan 阶段也不显示备用文本。

### 值的来源

dbf 中 1 条 CARD_TAG 记录——静态配置到特定卡牌上。

### 生命周期

卡牌加载时从 dbf 读取，对局期间不变。每次需要渲染卡牌文本时读取。

## 代码引用

### CardTextBuilder.cs — `GetAltTextIndex()`（行 33）

```csharp
protected int GetAltTextIndex(Entity entity)
{
    int tag = entity.GetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT);
    if (tag == 0)
    {
        return 0;
    }
    if (entity.HasTag(GAME_TAG.SUPPRESS_ALT_CARD_TEXT_FOR_OPPONENT))
    {
        if (GameState.Get() != null && (GameState.Get().IsMulliganPhase() || GameState.Get().IsMulliganPhasePending()))
        {
            return 0;
        }
        if (entity.GetController() != GameState.Get().GetFriendlySidePlayer())
        {
            return 0;
        }
    }
```

逻辑链：先检查是否有 `USE_ALTERNATE_CARD_TEXT`（无则返回 0/默认文本）→ 再检查 `SUPPRESS_ALT_CARD_TEXT_FOR_OPPONENT` → 如果有此 tag，在 Mulligan 阶段或当前玩家非控制者时返回 0（即对手看不到备用文本）。只有卡牌的控制者能看到备用文本。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| USE_ALTERNATE_CARD_TEXT | 955 | 前提条件——先用此 tag 启用备用文本，4300 再决定是否对对手隐藏 |
| OVERRIDECARDTEXTBUILDER | 676 | 相关卡牌文本系统——指定自定义 CardTextBuilder |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 备用文本对所有人可见（前提是 USE_ALTERNATE_CARD_TEXT 启用） |
| 1 | 备用文本仅对控制者可见，对对手隐藏 |
