# IS_CURRENT_TURN_AN_EXTRA_TURN (547)

## 机制

当前回合是否为额外回合——标记在 GameEntity 上，表示当前正在进行的回合是通过效果获取的额外回合（如法师任务奖励"打开时空之门"获得的额外回合）。与 EXTRA_TURNS_TAKEN_THIS_GAME (548) 配对使用。

### 冒险模式中的行为

`MissionEntity.HandleStartOfTurn()` 在每个回合开始时检查此 tag：若当前回合是额外回合，**跳过**冒险模式的常规回合开始处理逻辑（如 Boss 的特殊回合触发事件）。这确保额外回合只进行正常的玩家回合操作，不触发脚本化的冒险事件。

```csharp
protected void HandleStartOfTurn(int turn)
{
    if (GameState.Get().GetGameEntity().GetTag(GAME_TAG.IS_CURRENT_TURN_AN_EXTRA_TURN) != 0)
    {
        return;  // 额外回合——跳过冒险事件
    }
    // ... 正常冒险回合处理
}
```

### 值的来源

运行时由服务端设定——当玩家触发"获得一个额外回合"效果时，服务端设置此 tag=1。CARD_TAG 中无记录（0 条）。

### 生命周期

- 额外回合开始：服务端 SET IS_CURRENT_TURN_AN_EXTRA_TURN=1
- 额外回合中：MissionEntity 等组件检查并跳过特定逻辑
- 额外回合结束：服务端清除 IS_CURRENT_TURN_AN_EXTRA_TURN=0
- EXTRA_TURNS_TAKEN_THIS_GAME 递增

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
IS_CURRENT_TURN_AN_EXTRA_TURN = 547,
```

### MissionEntity.cs — 额外回合跳过冒险事件
```csharp
protected void HandleStartOfTurn(int turn)
{
    if (GameState.Get().GetGameEntity()
        .GetTag(GAME_TAG.IS_CURRENT_TURN_AN_EXTRA_TURN) != 0)
    {
        return;
    }
    // ... normal mission turn handling
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXTRA_TURNS_TAKEN_THIS_GAME | 548 | 本局已获得的额外回合数——与 IS_CURRENT_TURN_AN_EXTRA_TURN 配对 |
| TURN | 20 | 回合计数——区分正常回合与额外回合 |
| NUM_TURNS_LEFT | 273 | 剩余回合——额外回合可能不消耗剩余回合数 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常回合 |
| 1 | 当前是额外回合 |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | SET 端代码——哪个效果/服务端方法负责 SetTag(IS_CURRENT_TURN_AN_EXTRA_TURN, 1) | 客户端仅查到 MissionEntity 中的 GetTag 消费端 | MissionEntity.HandleStartOfTurn 中有使用 |
