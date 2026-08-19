# DONT_SUPPRESS_SUMMON_VO (2440)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

DONT_SUPPRESS_SUMMON_VO 是一个覆盖标记 tag，用于在全局召唤语音被抑制的情况下，允许特定实体仍然播放召唤语音（VO, Voice Over）。它是召唤语音抑制系统的"豁免"机制。

当实体或玩家持有 `SUPPRESS_ALL_SUMMON_VO` 或 `SUPPRESS_SUMMON_VO_FOR_PLAYER` 时，召唤语音被全局抑制。但如果实体的 `DONT_SUPPRESS_SUMMON_VO == 1`，则该实体豁免此抑制——语音正常播放。

客户端在两处使用此 tag：
1. **`Card.WillSuppressPlaySounds()`**：决定是否抑制播放声音。当全局抑制激活时，检查此 tag 是否为 1——如果是则不抑制。
2. **`SuperSpell` 视觉效果处理**：在遍历视觉目标并抑制声音时，逐个检查每个目标实体是否持有此 tag（值为 1），持有则跳过抑制。

### 值的来源

dbf 无记录。推测游戏中的某些 power 脚本在运行时将特定实体的此 tag 设为 1，以便在批量召唤动画中豁免特定实体的语音抑制。客户端只读取此 tag。

### 生命周期

推测在对局中随实体生成时由服务端或 power 脚本设置，对局中不变。

## 代码引用

### Card.cs — `WillSuppressPlaySounds()`（行：1024）

```csharp
public bool WillSuppressPlaySounds()
{
    if ((this.GetEntity() != null
            && this.GetEntity().HasTag(GAME_TAG.SUPPRESS_ALL_SUMMON_VO))
        || this.GetController().HasTag(GAME_TAG.SUPPRESS_SUMMON_VO_FOR_PLAYER))
    {
        return this.GetEntity().GetTag(GAME_TAG.DONT_SUPPRESS_SUMMON_VO) != 1;
    }
    return this.m_suppressPlaySoundCount > 0;
}
```

判断是否抑制音效播放。当实体持有 `SUPPRESS_ALL_SUMMON_VO` 或控制者持有 `SUPPRESS_SUMMON_VO_FOR_PLAYER` 时，检查 `DONT_SUPPRESS_SUMMON_VO`——如果此 tag 值为 1，返回 false（不抑制，语音播放）；否则返回 true（抑制）。当没有全局抑制时，由内部计数器 `m_suppressPlaySoundCount` 决定。

### SuperSpell.cs — 视觉目标声音抑制（行：1587）

```csharp
if (!this.m_TargetInfo.SuppressPlaySounds)
{
    return;
}
for (int i = 0; i < this.m_visualTargets.Count; i++)
{
    Card component = this.m_visualTargets[i].GetComponent<Card>();
    if (!(component == null))
    {
        if (component.GetEntity().GetTag(GAME_TAG.DONT_SUPPRESS_SUMMON_VO) == 1)
        {
            return;
        }
        component.SuppressPlaySounds(true);
    }
}
```

在 SuperSpell 处理视觉目标时，如果 `SuppressPlaySounds` 标志为 true，遍历所有视觉目标 Card 组件。对每个 Card，先检查其实体是否持有 `DONT_SUPPRESS_SUMMON_VO == 1`——如果任一目标持有此豁免 tag，**整个遍历提前返回**（不抑制任何目标的声音）。这是一个"all or nothing"的豁免：只要有一个目标豁免，就全部不抑制。注意这与 `Card.WillSuppressPlaySounds()` 的行为不同——那里每个实体只豁免自己的声音，不影响其他实体。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_ALL_SUMMON_VO | 1458 | 全局召唤语音抑制——DONT_SUPPRESS 是对此抑制的豁免 |
| SUPPRESS_SUMMON_VO_FOR_PLAYER | 1521 | 玩家级召唤语音抑制——DONT_SUPPRESS 同样豁免 |
| FORCE_NO_CUSTOM_SPELLS | 1529 | 同一 Card.cs 方法中相邻检查的另一个抑制 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 豁免召唤语音抑制——该实体的召唤语音正常播放 |
| 0 或不存在 | 遵循正常的抑制规则（可能被抑制） |

## dbf

dbf 无记录——此 tag 为纯运行时 tag，推测由 power 脚本或服务端在特定条件下动态设置。
