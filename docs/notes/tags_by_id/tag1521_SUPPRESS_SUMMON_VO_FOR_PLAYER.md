# SUPPRESS_SUMMON_VO_FOR_PLAYER (1521)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 设置在玩家实体（Player）上，抑制该玩家的召唤语音（VO）。客户端在 `Card.WillSuppressPlaySounds()` 中检查控制器（玩家）是否具有此 tag：若为 true 且实体的 `DONT_SUPPRESS_SUMMON_VO` tag 不为 1，则抑制该玩家所有随从的召唤音效。

该逻辑与另一个 tag `SUPPRESS_ALL_SUMMON_VO`（设置在单个实体上，抑制该特定实体的召唤语音）形成互补——前者是玩家级别的集体抑制，后者是实体级别的单独抑制。两者通过 `||` 并列检查，任一为 true 即触发抑制。`DONT_SUPPRESS_SUMMON_VO` 作为反向覆盖开关——即使玩家级别的抑制开启，若实体有此 tag 且值为 1，仍然播放召唤语音。代码中还有第三条路径：`m_suppressPlaySoundCount > 0`——这是本地代码触发的抑制（非 tag 驱动），通过 `SuppressActorTriggerSpell()` 方法控制，与 tag 抑制并行，任一满足即生效。

写入方未在客户端代码中暴露，推测由服务端根据对局场景（如大量随从同时召唤造成的音效混乱、或特定的游戏模式规则）设置。dbf 无静态配置记录。

## 代码引用

### Card.cs — `WillSuppressPlaySounds()`（行：1020-1027）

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

两级抑制逻辑：(1) 实体级：`SUPPRESS_ALL_SUMMON_VO` 抑制单个实体；(2) 玩家级：`SUPPRESS_SUMMON_VO_FOR_PLAYER` 抑制该玩家所有实体。通过 `||` 并列，任一满足即进入抑制路径。但 `DONT_SUPPRESS_SUMMON_VO` 作为例外开关——值为 1 时即使玩家级或实体级抑制开启，仍播放语音。

### GAME_TAG.cs — 枚举定义（行：1547）

```csharp
SUPPRESS_SUMMON_VO_FOR_PLAYER = 1521,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_ALL_SUMMON_VO | 1458 | 同一代码块中通过 `\|\|` 并列，实体级别的召唤语音抑制 |
| DONT_SUPPRESS_SUMMON_VO | 2440 | 反向覆盖开关——值为 1 时跳过抑制，即使玩家级或实体级抑制已开启 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不抑制，正常播放召唤语音 |
| 1 | 抑制该玩家所有随从的召唤语音（除非实体有 DONT_SUPPRESS_SUMMON_VO=1） |

dbf 无记录——纯运行时 tag，设置在 Player 实体上。推测由服务端按对局场景设置。
