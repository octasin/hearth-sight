# DONT_SUPPRESS_KEYWORD_VO (2636)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

DONT_SUPPRESS_KEYWORD_VO 是客户端音频系统的覆盖开关——当 game entity 上有此 tag 时，即使在其他情况下会被抑制的关键词语音（Keyword VO），也强制播放。

客户端在 PlayMaker 动作系统的音频播放逻辑中检查此 tag：
- **AudioPlayClipAction**：`m_IsKeywordVO && gameEntity.HasTag(DONT_SUPPRESS_KEYWORD_VO)` 时，跳过关键词 VO 的抑制逻辑
- **AudioPlaythroughAction**：相同的检查模式，`m_IsKeywordVO && gameEntity.HasTag(DONT_SUPPRESS_KEYWORD_VO)` 允许关键词 VO 通过

两种音频动作中的逻辑完全一致：当 game entity 有此 tag 时，设置 `flag = true`，使后续的 `SUPPRESS_ALL_SUMMON_VO` 抑制检查被绕过（`!flag` 条件不满足，不进入抑制分支）。

此 tag dbf 无记录（纯运行时 tag）。从名称推断，`DONT_SUPPRESS_KEYWORD_VO` 的"不抑制关键词 VO"语义暗示它是作为特定场景下的修复/覆盖开关设计的——当某些对局参数或模式会导致关键词 VO 被错误抑制时，此 tag 提供绕过机制。写入方推测在服务端动态设置，具体触发场景客户端代码未暴露。

## 代码引用

### AudioPlayClipAction.cs — Play 方法（行: 41-57）

```csharp
private void Play()
{
    if (this.m_Sound == null)
    {
        base.Finish();
        return;
    }
    bool flag = this.m_IsKeywordVO && GameState.Get() != null 
        && GameState.Get().GetGameEntity().HasTag(GAME_TAG.DONT_SUPPRESS_KEYWORD_VO);
    Actor actor = this.GetActor();
    if (!this.m_SkipSuppressEntitySoundCheck && actor != null 
        && actor.GetEntity() != null 
        && actor.GetEntity().HasTag(GAME_TAG.SUPPRES_ALL_SOUNDS_FOR_ENTITY))
    {
        base.Finish();
        return;
    }
    if (this.m_IsMinionSummonVO && !flag 
        && (GameState.Get() == null || (actor != null && actor.GetEntity() != null 
        && actor.GetEntity().HasTag(GAME_TAG.SUPPRESS_ALL_SUMMON_VO))))
    {
        base.Finish();
        return;
    }
```

`flag` 变量在 `m_IsKeywordVO && HasTag(DONT_SUPPRESS_KEYWORD_VO)` 时为 true。此 flag 用于 bypass 后续的随从召唤 VO 抑制逻辑（`this.m_IsMinionSummonVO && !flag`）。

### AudioPlaythroughAction.cs — Play 方法（行: 48-66）

```csharp
private void Play()
{
    AudioSource source = this.GetSource();
    if (source == null)
    {
        base.Fsm.Event(this.m_FinishedEvent);
        base.Finish();
        return;
    }
    bool flag = this.m_IsKeywordVO && GameState.Get() != null 
        && GameState.Get().GetGameEntity().HasTag(GAME_TAG.DONT_SUPPRESS_KEYWORD_VO);
    if (this.m_IsMinionSummonVO && !flag)
    {
        Actor actor = this.GetActor();
        if (actor != null && actor.GetEntity() != null 
            && actor.GetEntity().HasTag(GAME_TAG.SUPPRESS_ALL_SUMMON_VO))
        {
            base.Fsm.Event(this.m_FinishedEvent);
            base.Finish();
            return;
        }
    }
```

完全相同的逻辑：`flag` = 关键词 VO 且 game entity 有 DONT_SUPPRESS_KEYWORD_VO。`!flag` 时进入随从召唤 VO 抑制检查。

### GAME_TAG.cs — 枚举定义（行: 1553）

```csharp
SUPPRESS_ALL_SUMMON_VO = 1458,
DONT_SUPPRESS_KEYWORD_VO = 2636,
```

## dbf 数据

无 dbf 记录——纯运行时 tag，由服务端动态控制。三无 tag（无代码写入逻辑见于客户端、无 dbf 静态配置）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_ALL_SUMMON_VO | 1458 | 同一代码路径中的下游抑制 tag——DONT_SUPPRESS_KEYWORD_VO 为 true 时绕过此抑制 |
| SUPPRES_ALL_SOUNDS_FOR_ENTITY | 3093 | 同一方法中的前置抑制 tag——在关键词 VO 检查之前执行，独立于 DONT_SUPPRESS 的 flag 控制 |

## 值语义

- 类型：布尔（从 `HasTag` 检查存在性推断）
- 值 = 1 或存在此 tag：关键词 VO 不被抑制，强制播放
- 值 = 0 或无此 tag：关键词 VO 遵循正常的抑制规则
- dbf 无记录，写入方推测在服务端（特殊模式/对局中动态设置），客户端只读
