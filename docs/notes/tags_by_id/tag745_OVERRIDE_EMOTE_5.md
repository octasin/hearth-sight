# OVERRIDE_EMOTE_5 (745)

## 机制

表情覆盖 5——OVERRIDE_EMOTE 系列的最后一个槽位（对应"威胁"表情），存储替代默认威胁表情的覆盖表情索引。挂载在 Player 实体上。

详细机制请参见 `tag740_OVERRIDE_EMOTE_0.md`——OVERRIDE_EMOTE_0 到 OVERRIDE_EMOTE_5 共享相同的读取逻辑（EmoteHandler 的 for 循环 `OVERRIDE_EMOTE_0 + i`）。

### 六个表情槽位

| Tag | ID | 默认表情 |
|-----|-----|---------|
| OVERRIDE_EMOTE_0 | 740 | Thanks (感谢) |
| OVERRIDE_EMOTE_1 | 741 | Well Played (打得好) |
| OVERRIDE_EMOTE_2 | 742 | Greetings (你好) |
| OVERRIDE_EMOTE_3 | 743 | Wow (惊叹) |
| OVERRIDE_EMOTE_4 | 744 | Oops (失误) |
| OVERRIDE_EMOTE_5 | 745 | Threaten (威胁) |

### 值的来源

运行时由游戏逻辑设定。CARD_TAG 中无记录（0 条）。

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
OVERRIDE_EMOTE_5 = 745,
```

### EmoteHandler.cs — 遍历覆盖表情（共享逻辑）
```csharp
for (int i = 0; i < 6; i++)
{
    int tag = friendlySidePlayer.GetTag(GAME_TAG.OVERRIDE_EMOTE_0 + i);
    // tag 值引用 m_EmoteOverrides 列表索引
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERRIDE_EMOTE_0 | 740 | 表情覆盖 0——同一系列起始，共享 EmoteHandler 遍历循环 |

## 值语义

**类型**：引用（表情覆盖列表索引）

| 值 | 含义 |
|----|------|
| 0 | 无覆盖——使用默认威胁表情 |
| N | m_EmoteOverrides 列表索引 |

CARD_TAG 中无记录。

## 未确认汇总

无。
