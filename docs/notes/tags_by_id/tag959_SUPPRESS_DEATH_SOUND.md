# SUPPRESS_DEATH_SOUND (959)

## 机制

禁止播放随从的死亡音效。当实体带有此 tag 时，`DeathSpellController.CanPlayDeathSound()` 返回 false，死亡 spell 中的音效组件被跳过（死亡动画是否独立播放未在客户端代码中确认）。

此 tag 与 `DEATHRATTLE_RETURN_ZONE` 并列检查——两者任一为 true 都禁止死亡音效。

CARD_TAG 中 0 条记录 —— 此 tag 由服务端运行时设置，不在 dbf 卡牌数据中静态定义。

### 值的来源

服务端运行时设置。

### 生命周期

- **写入**：服务端通过 tag 变更推送设置
- **读取**：`DeathSpellController.CanPlayDeathSound()` 在播放死亡 spell 时检查
- **变化**：对局期间设置后不变（实体死亡时检查一次）

## 代码引用

### DeathSpellController.cs — `CanPlayDeathSound()`（行：124-127）

```csharp
private bool CanPlayDeathSound(Entity entity)
{
    return !entity.HasTag(GAME_TAG.DEATHRATTLE_RETURN_ZONE) 
        && !entity.HasTag(GAME_TAG.SUPPRESS_DEATH_SOUND);
}
```

死亡 spell 播放前的音效检查。两个条件任一满足即静音。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEATHRATTLE_RETURN_ZONE | 850 | 与本 tag 并列检查——两者任一为 true 都禁止死亡音效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常播放死亡音效（默认） |
| 1 | 禁止播放死亡音效 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 哪些卡牌/场景会设置此 tag——是特定卡牌效果还是游戏事件触发 | 服务端逻辑——客户端仅消费 tag | 可能是 token/衍生物或特定效果下使用 |
