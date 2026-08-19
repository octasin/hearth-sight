# OVERRIDE_EMOTE_1 (741)

## 机制

表情覆盖槽位 2（槽位索引从 0 开始，741 = OVERRIDE_EMOTE_0 + 1）。炉石每个英雄有 6 个标准表情槽位，对应 `OVERRIDE_EMOTE_0` 到 `OVERRIDE_EMOTE_5`（740-745）。当英雄为特殊皮肤（替代英雄皮肤、联动角色）时，这些 tag 存储替代表情的引用 ID，使英雄使用自定义语音/动画代替默认表情。

客户端 `EmoteHandler` 通过 `GetTag(GAME_TAG.OVERRIDE_EMOTE_0 + i)` 迭代检查 6 个槽位——将每个槽位的值作为索引到 `m_EmoteOverrides` 列表中查找对应的自定义表情资源。如果找到有效的覆盖表情，就用它替换对应槽位的默认表情。此逻辑在己方 Hero（行 58）和对手 Hero（行 410）上都执行。

`Player.cs` 的 `OnTagChanged` 中也处理此系列 tag——当 OVERRIDE_EMOTE 系列 tag 值变化时，调用 `EmoteHandler.ChangeAvailableEmotes()` 刷新可用表情。

### 值的来源

已确认来自服务端——客户端通过 `GetTag` 从 Player 实体读取。dbf（CARD_TAG）中无卡牌静态设置此 tag（查询 0 条记录），说明值可能是服务端从 HeroSkin 或其他皮肤数据库中加载并写入 Player 实体。

### 生命周期

对局开始时由服务端加载皮肤配置，写入 Player 实体上的对应 tag。`OnTagChanged` 中的处理表明客户端支持此 tag 在运行时变化——变化时自动刷新表情选项。

## 代码引用

### EmoteHandler.cs — 构造函数，己方 Hero 表情覆盖（行：56-72）
```csharp
Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
for (int i = 0; i < 6; i++)
{
    int tag = friendlySidePlayer.GetTag(GAME_TAG.OVERRIDE_EMOTE_0 + i);
    if (tag > 0 && tag < this.m_EmoteOverrides.Count && (this.m_EmoteOverrides[tag].ShouldPlayerUseEmoteOverride(friendlySidePlayer) || GameState.Get().GetBooleanGameOption(GameEntityOption.USES_PREMIUM_EMOTES)))
    {
        EmoteOption emoteOption2 = this.m_EmoteOverrides[tag];
        if (emoteOption2 == null || emoteOption2.gameObject == null)
        {
            Debug.LogError(string.Format("EmoteHandler contains an emote override tag for {0} that is missing or has no gameObject.", this.m_availableEmotes[i].m_EmoteType));
        }
        else
        {
            this.m_availableEmotes[i].gameObject.SetActive(false);
            this.m_availableEmotes[i] = emoteOption2;
            TransformUtil.CopyWorld(this.m_availableEmotes[i], this.m_DefaultEmotes[i]);
            this.m_availableEmotes[i].gameObject.SetActive(true);
        }
    }
}
```
己方 Hero 的表情覆盖：循环 0-5 槽位，通过 `GetTag(OVERRIDE_EMOTE_0 + i)` 读取每个槽位的覆盖值，用覆盖表情替换默认表情。

### EmoteHandler.cs — `IsValidEmoteTypeForOpponent()`，对手 Hero 表情覆盖（行：407-414）
```csharp
Player opposingSidePlayer = GameState.Get().GetOpposingSidePlayer();
for (int i = 0; i < 6; i++)
{
    int tag = opposingSidePlayer.GetTag(GAME_TAG.OVERRIDE_EMOTE_0 + i);
    if (tag > 0 && tag < this.m_EmoteOverrides.Count && this.m_EmoteOverrides[tag].CanPlayerUseEmoteType(opposingSidePlayer))
    {
        list[i] = this.m_EmoteOverrides[tag];
    }
}
```
对手 Hero 的表情覆盖：同样循环 6 个槽位读取覆盖值，用于判断对手有哪些可用表情类型。

### Player.cs — `OnTagChanged()`，表情覆盖变化响应（行：1250-1258）
```csharp
if (tag - GAME_TAG.OVERRIDE_EMOTE_0 > 5)
{
    return;
}
if (EmoteHandler.Get() != null)
{
    EmoteHandler.Get().ChangeAvailableEmotes();
    return;
}
```
当 OVERRIDE_EMOTE 系列 tag 值变化时（且差值在 0-5 范围内），触发 `EmoteHandler.ChangeAvailableEmotes()` 刷新 UI 中的可用表情。

### ICC_08_Finale.cs — 冒险模式 Boss 特殊表情检查（行：159）
```csharp
if (opposingSidePlayer.GetTag(GAME_TAG.OVERRIDE_EMOTE_0) != this.PRIEST_GREETINGS_DISABLED_EMOTE_OVERRIDE_ID)
{
    base.PlayEmoteResponse(emoteType, emoteSpell);
    return;
}
```
ICC 巫妖王冒险中，检查对手（玩家）的 OVERRIDE_EMOTE_0 值来判断是否禁用了牧师的问候表情（特定互动彩蛋）。

### GAME_TAG.cs — 枚举定义（行：1417-1419）
```csharp
OVERRIDE_EMOTE_0 = 740,
OVERRIDE_EMOTE_1,
```
注：C# 枚举无显式赋值时自动递增，`OVERRIDE_EMOTE_1` 等价于 741。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERRIDE_EMOTE_0 | 740 | 表情覆盖槽位 1，同一循环中的前一个槽位 |
| OVERRIDE_EMOTE_2 | 742 | 表情覆盖槽位 3，同一循环中的后一个槽位 |
| OVERRIDE_EMOTE_3 | 743 | 表情覆盖槽位 4 |
| OVERRIDE_EMOTE_4 | 744 | 表情覆盖槽位 5 |
| OVERRIDE_EMOTE_5 | 745 | 表情覆盖槽位 6 |

## 值语义

**类型**：数值（引用 m_EmoteOverrides 列表索引）

| 值 | 含义 |
|----|------|
| 0 | 无覆盖（或无效索引），使用默认表情 |
| N (>0, < m_EmoteOverrides.Count) | 使用 m_EmoteOverrides 列表中索引为 N 的自定义表情 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 值由谁写入 Player 实体——是服务端从 HeroSkin 表加载，还是 dbf 中其他表 | 客户端仅读取已有值，写入逻辑在服务端 | CARD_TAG 无记录；客户端 `OnTagChanged` 可响应运行时变化 |
| 2 | m_EmoteOverrides 列表内容由谁填充——是客户端从资源加载，还是服务端下发 | 客户端数据加载逻辑需要进一步追踪 | EmoteHandler 中此列表包含所有可能的覆盖表情对象 |
