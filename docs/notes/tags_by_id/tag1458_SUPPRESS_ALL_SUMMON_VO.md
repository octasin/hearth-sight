> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 1 record (CARD_TAG 1) | `_query_card_tag.py` → 1 card
> 🔵 客户端可验证

# SUPPRESS_ALL_SUMMON_VO (1458)

## 机制

这是一个布尔型 tag，标记一张随从卡牌的召唤语音（Summon VO）在登场时被完全抑制——不播放召唤台词、不播放召唤音效。

客户端代码在三处消费此 tag，覆盖不同的音频播放路径：

1. **Card.cs**：`Card.WillSuppressPlaySounds()` 检查实体是否有此 tag，如果有且 DONT_SUPPRESS_SUMMON_VO 不为 1，则抑制所有播放声音。
2. **AudioPlayClipAction.cs**：PlayMaker 的音频片段播放 Action 中，如果正在播放的是随从召唤 VO（`m_IsMinionSummonVO`），检查实体是否有此 tag，有则立即终止播放。
3. **AudioPlaythroughAction.cs**：PlayMaker 的音频穿透播放 Action 中，相同的逻辑——如果实体有此 tag 且当前是召唤 VO，跳过播放。

值得注意的是，存在一个反向控制 tag：`DONT_SUPPRESS_SUMMON_VO`——如果同时设置了此 tag，即使有 SUPPRESS_ALL_SUMMON_VO 也会正常播放语音。这是一个"覆盖抑制"的二次开关。

此外，还存在一个玩家级别的抑制 tag：`SUPPRESS_SUMMON_VO_FOR_PLAYER`，设置在 Player 实体上，效果类似但作用于该玩家的所有随从。

### 值的来源

值主要来自 dbf 静态数据（CARD_TAG.json，1 条记录，cardId=73351，值=1）。也可能由服务端运行时设置。客户端仅读取（HasTag），未发现 SetTag 写入。

### 生命周期

推测在卡牌实体创建时从 dbf 加载（或由服务端设置），对局期间不变。

## 代码引用

### Card.cs — `WillSuppressPlaySounds()`（行：1022）
```csharp
public bool WillSuppressPlaySounds()
{
    if ((this.GetEntity() != null && this.GetEntity().HasTag(GAME_TAG.SUPPRESS_ALL_SUMMON_VO)) || this.GetController().HasTag(GAME_TAG.SUPPRESS_SUMMON_VO_FOR_PLAYER))
    {
        return this.GetEntity().GetTag(GAME_TAG.DONT_SUPPRESS_SUMMON_VO) != 1;
    }
    return this.m_suppressPlaySoundCount > 0;
}
```
Card 的播放声音抑制判断：如果实体有 SUPPRESS_ALL_SUMMON_VO（或玩家有 SUPPRESS_SUMMON_VO_FOR_PLAYER），且没有 DONT_SUPPRESS_SUMMON_VO 的反向豁免，则抑制所有播放声音。

### AudioPlayClipAction.cs — PlayMaker 音频片段（行：55）
```csharp
bool flag = this.m_IsKeywordVO && GameState.Get() != null && GameState.Get().GetGameEntity().HasTag(GAME_TAG.DONT_SUPPRESS_KEYWORD_VO);
Actor actor = this.GetActor();
if (!this.m_SkipSuppressEntitySoundCheck && actor != null && actor.GetEntity() != null && actor.GetEntity().HasTag(GAME_TAG.SUPPRES_ALL_SOUNDS_FOR_ENTITY))
{
    base.Finish();
    return;
}
if (this.m_IsMinionSummonVO && !flag && (GameState.Get() == null || (actor != null && actor.GetEntity() != null && actor.GetEntity().HasTag(GAME_TAG.SUPPRESS_ALL_SUMMON_VO))))
{
    base.Finish();
    return;
}
```
PlayMaker 的音频片段 Action 在播放前检查：如果是随从召唤 VO 且实体有 SUPPRESS_ALL_SUMMON_VO，则调用 `base.Finish()` 终止（跳过播放）。有一个前置检查：如果实体有 SUPPRES_ALL_SOUNDS_FOR_ENTITY，则对所有声音生效（更广泛的抑制）。

### AudioPlaythroughAction.cs — PlayMaker 音频穿透（行：61）
```csharp
if (this.m_IsMinionSummonVO && !flag)
{
    Actor actor = this.GetActor();
    if (actor != null && actor.GetEntity() != null && actor.GetEntity().HasTag(GAME_TAG.SUPPRESS_ALL_SUMMON_VO))
    {
        base.Fsm.Event(this.m_FinishedEvent);
        base.Finish();
        return;
    }
}
```
PlayMaker 的音频穿透 Action 中的相同逻辑：如果是随从召唤 VO 且实体有 SUPPRESS_ALL_SUMMON_VO，触发完成事件并终止（跳过穿透播放）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_SUMMON_VO_FOR_PLAYER | 1281 | 玩家级别的召唤语音抑制，在 WillSuppressPlaySounds 中与 SUPPRESS_ALL_SUMMON_VO 并列判断（OR 关系） |
| DONT_SUPPRESS_SUMMON_VO | 1291 | 反向豁免 tag——即使有 SUPPRESS_ALL_SUMMON_VO，若此 tag 为 1 仍正常播放语音 |
| DONT_SUPPRESS_KEYWORD_VO | 2580 | 关键词语音的反向豁免，在 AudioPlayClipAction 中与 SUPPRESS_ALL_SUMMON_VO 的 flag 判断配合使用 |
| SUPPRES_ALL_SOUNDS_FOR_ENTITY | 1296 | 更广泛的音频抑制，在 AudioPlayClipAction 中作为前置检查（抑制所有声音，不限于召唤 VO） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常播放召唤语音 |
| 1 | 抑制此随从的所有召唤语音（除非有 DONT_SUPPRESS_SUMMON_VO 豁免） |

dbf 中 1 条记录（cardId=73351），值为 1。
