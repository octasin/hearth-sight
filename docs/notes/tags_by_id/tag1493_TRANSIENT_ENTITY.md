# TRANSIENT_ENTITY (1493)

## 机制

标记一个实体为"瞬态实体"，目前仅在酒馆战棋中消费。当友方玩家的终结技（finisher）动画播放时，客户端检查对手英雄是否满足三个条件：(1) 棋盘状态为 COMBAT，(2) 对手英雄持有 TRANSIENT_ENTITY tag，(3) 对手英雄当前生命值 < 0。全部满足则直接触发"对手英雄已战败"的视觉表现。

### 值的来源

当前 dbf 中无任何卡牌设置此 tag（CARD_TAG 记录数为 0）。客户端仅找到 BaconBoard.cs 一处 HasTag 消费端引用。未找到任何 SetTag 调用——推测由服务端在对局中动态赋值。

### 生命周期

客户端不写入此 tag，仅在终结技动画回调中读取一次。写入端不在客户端代码中。

## 代码引用

### GAME_TAG.cs — enum 定义（行 1825）
```csharp
// Token: 0x04010DB3 RID: 69043
TRANSIENT_ENTITY = 1493,
```

### BaconBoard.cs — `FriendlyPlayerFinisherCalled()`（行 570）
```csharp
public void FriendlyPlayerFinisherCalled()
{
    Entity hero = GameState.Get().GetOpposingSidePlayer().GetHero();
    if (this.m_currentBoardState == TAG_BOARD_VISUAL_STATE.COMBAT
        && hero.HasTag(GAME_TAG.TRANSIENT_ENTITY)
        && hero.GetCurrentHealth() < 0)
    {
        this.SetOpponentHeroDefeated();
    }
}
```
战棋战斗阶段，友方玩家终结技动画被调用时：棋盘状态=COMBAT + 对手有 TRANSIENT_ENTITY + 对手生命<0 → 直接调用 SetOpponentHeroDefeated() 播放战败动画。这是一种客户端预测性处理——不等服务端通知直接展示结果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| 无 | - | 无已知关联 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 不存在 | 普通实体 |
| 1 | 瞬态实体——客户端可预测性展示战败动画 |

CARD_TAG 中无记录（0 条）。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 谁在什么时机设置 TRANSIENT_ENTITY | 客户端 Assembly-CSharp 全量搜索未找到 SetTag 调用 | 推测服务端在英雄被击败后设置；与 health<0 组合检查暗示与死亡状态相关 |
| 2 | tag 是否仅用于酒馆战棋 | 客户端仅找到 BaconBoard.cs 一处引用 | 服务端可能有其他用途但客户端不可见 |
