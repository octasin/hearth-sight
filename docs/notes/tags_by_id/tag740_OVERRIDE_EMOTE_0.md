# OVERRIDE_EMOTE_0 (740)

## 机制

表情覆盖 0——OVERRIDE_EMOTE 系列的第一个槽位（对应"感谢"表情），存储替代默认表情的覆盖表情索引。与 OVERRIDE_EMOTE_1 到 OVERRIDE_EMOTE_5 一起构成 6 个表情槽位的覆盖系统，挂载在 Player 实体上。

### EmoteHandler 中的使用

`EmoteHandler` 在初始化时遍历 6 个覆盖槽位：
```csharp
for (int i = 0; i < 6; i++)
{
    int tag = friendlySidePlayer.GetTag(GAME_TAG.OVERRIDE_EMOTE_0 + i);
    if (tag > 0 && tag < this.m_EmoteOverrides.Count && ...)
    {
        EmoteOption emoteOption2 = this.m_EmoteOverrides[tag];
        // 使用覆盖表情替代默认表情
    }
}
```

### 六个表情槽位

| Tag | ID | 默认表情 |
|-----|-----|---------|
| OVERRIDE_EMOTE_0 | 740 | Thanks (感谢) |
| OVERRIDE_EMOTE_1 | 741 | Well Played (打得好) |
| OVERRIDE_EMOTE_2 | 742 | Greetings (你好) |
| OVERRIDE_EMOTE_3 | 743 | Wow (惊叹) |
| OVERRIDE_EMOTE_4 | 744 | Oops (失误) |
| OVERRIDE_EMOTE_5 | 745 | Threaten (威胁) |

标签值引用 `m_EmoteOverrides` 列表中的索引——用于替代英雄（alternate heroes）和特殊皮肤的自定义表情。

### 值的来源

运行时由游戏逻辑设定（选英雄时根据皮肤设定）。CARD_TAG 中无记录（0 条）。

### 生命周期

- 对局开始：根据玩家选择的英雄皮肤设定
- 对局中：不变
- EmoteHandler 初始化/表情显示时读取

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
OVERRIDE_EMOTE_0 = 740,
```

### EmoteHandler.cs — 遍历覆盖表情槽位
```csharp
Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
for (int i = 0; i < 6; i++)
{
    int tag = friendlySidePlayer.GetTag(GAME_TAG.OVERRIDE_EMOTE_0 + i);
    if (tag > 0 && tag < this.m_EmoteOverrides.Count 
        && (this.m_EmoteOverrides[tag].ShouldPlayerUseEmoteOverride(friendlySidePlayer) 
            || GameState.Get().GetBooleanGameOption(GameEntityOption.USES_PREMIUM_EMOTES)))
    {
        EmoteOption emoteOption2 = this.m_EmoteOverrides[tag];
        // ... setup emote override
    }
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERRIDE_EMOTE_1 | 741 | 表情覆盖 1——同一系列的第二个槽位（Well Played） |
| OVERRIDE_EMOTE_5 | 745 | 表情覆盖 5——同一系列的最后一个槽位（Threaten） |
| CARD_TARGET | 23 | 表情目标——EmoteHandler 同样处理的目标 entity ID |

## 值语义

**类型**：引用（表情覆盖列表索引）

| 值 | 含义 |
|----|------|
| 0 | 无覆盖——使用默认表情 |
| N | m_EmoteOverrides 列表中的索引——替代表情 |

CARD_TAG 中无记录。

## 未确认汇总

无。EmoteHandler.cs 完整描述了表情覆盖的读取和使用循环。
