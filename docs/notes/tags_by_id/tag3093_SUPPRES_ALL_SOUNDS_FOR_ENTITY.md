# SUPPRES_ALL_SOUNDS_FOR_ENTITY (3093)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag, SetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

SUPPRES_ALL_SOUNDS_FOR_ENTITY 是一个运行时标记，用于静音某个实体的所有音效播放。

消费场景包含**写入侧**和**读取侧**：

**写入侧（TeammateViewer）**：在 `SetTagsForTeammateEntity()` 中（行 370），为队友的随从实体通过 `SetTag` 设置为 true。在双打模式中，队友的随从以"观察者视角"展示在己方界面上——这些随从的声音应该被静音，因为它们不属于己方。写入行为是显式的 `SetTag<bool>(SUPPRES_ALL_SOUNDS_FOR_ENTITY, true)`。

**读取侧（AudioPlayClipAction）**：在 `Play()` 方法中（行 50），如果 actor 关联的实体拥有此 tag 且未被 `m_SkipSuppressEntitySoundCheck` 跳过，则直接 Finish（不播放音效）。

该 tag 与 `SUPPRESS_ALL_SUMMON_VO` 是并列的两个声音抑制标记——前者抑制全部音效，后者仅抑制召唤语音。`DONT_SUPPRESS_KEYWORD_VO` 则是一个例外标记：即使有抑制标记，关键词语音仍可播放。

dbf 中无记录——这是一个纯运行时 tag。

### 值的来源

运行时由 `TeammateViewer.SetTagsForTeammateEntity()` 通过 SetTag 设置为 true。客户端代码既有写入也有消费。

### 生命周期

队友实体创建时被设置为 true。在对局期间，该实体的音效播放尝试会被 `AudioPlayClipAction.Play()` 拦截。清除逻辑未在客户端代码中——推测实体的 tag 在对局结束或实体销毁时自然清理。

## 代码引用

### TeammateViewer.cs — `SetTagsForTeammateEntity()` 写入侧（行：364-378）

```csharp
protected void SetTagsForTeammateEntity(global::Entity entity, TeammateEntityData entityData, TagMap defTags, TAG_ZONE zone)
{
    entity.ReplaceTags(defTags);
    entity.SetTag(GAME_TAG.ENTITY_ID, entityData.EntityID);
    entity.SetTag<TAG_ZONE>(GAME_TAG.ZONE, zone);
    entity.SetTag(GAME_TAG.CONTROLLER, entityData.Friendly ? GameState.Get().GetFriendlyPlayerId() : GameState.Get().GetOpposingPlayerId());
    entity.SetTag<bool>(GAME_TAG.SUPPRES_ALL_SOUNDS_FOR_ENTITY, true);
    entity.SetTag(GAME_TAG.CARDTYPE, entityData.Type);
    entity.SetTag(GAME_TAG.TAUNT, 0);
    if (entityData.HasZonePos)
    {
        entity.SetTag(GAME_TAG.ZONE_POSITION, entityData.ZonePos);
    }
    entity.SetTags(entityData.Tags);
}
```

写入侧：`SetTag<bool>` 显式将 tag 设为 true。这是在为队友的随从创建实体表示时执行的——在己方界面上渲染的队友随从需要静音。

### HutongGames/PlayMaker/Actions/AudioPlayClipAction.cs — `Play()` 读取侧（行：41-59）

```csharp
private void Play()
{
    if (this.m_Sound == null)
    {
        base.Finish();
        return;
    }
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

消费代码：两个抑制条件——(1) SUPPRES_ALL_SOUNDS_FOR_ENTITY 抑制全部音效；(2) SUPPRESS_ALL_SUMMON_VO 仅抑制召唤语音（minion summon VO）。`m_SkipSuppressEntitySoundCheck` 和 `DONT_SUPPRESS_KEYWORD_VO` 提供例外路径。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_ALL_SUMMON_VO | 1458 | 同 `Play()` 代码块——与 SUPPRES_ALL_SOUNDS_FOR_ENTITY 并列的声音抑制，但仅针对召唤语音而非全部音效 |
| DONT_SUPPRESS_KEYWORD_VO | 2636 | 同 `Play()` 代码块——例外标记：即使有抑制，关键词语音仍可播放 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| true (1) | 静音该实体的所有音效播放 |
| false (0) / 无此 tag | 正常播放音效 |
