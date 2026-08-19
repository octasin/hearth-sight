# PHASED_RESTART (888)

## 机制

控制多阶段任务模式下的阶段切换行为。当 GameEntity 设置了此 tag 且值为 1 时，正常对局结束不再触发游戏结束流程，而是改为"阶段完成 + 重新开始"——完成当前阶段并重新开始下一阶段对局。

具体行为（在 `PhasedMissionEntity.NotifyOfGameOver` 中）：
1. 游戏到达结束条件（一方血量归零 / 满足任务目标）
2. 检查 GameEntity 的 `PHASED_RESTART` tag
3. 若值为 1：调用 `PhaseComplete()`（播放去饱和屏幕特效、显示阶段完成弹窗），然后调用 `GameState.Get().Restart()` 重新开始对局
4. 若值不为 1：正常触发 `base.NotifyOfGameOver(gameResult)`，按标准流程结束游戏

**退出循环**：此 tag 必须存在某种机制在最终阶段切换为 0（或不设置），否则游戏会无限循环。可能的退出路径：子类覆盖 `NotifyOfGameOver` 在最后阶段直接调用 `base.NotifyOfGameOver`、服务端在最终阶段推送 tag=0、或在阶段配置中最后一阶段不设置此 tag。客户端基类代码中未找到退出循环的实现——此逻辑应在子类或服务端。

CARD_TAG 中 0 条记录 —— 此 tag 不在卡牌数据中定义，由服务端或关卡配置在运行时设置到 GameEntity。

### 值的来源

服务端运行时设置。此 tag 属于 GameEntity 级别（非卡牌实体），在关卡/Mission 配置中由 PhasedMissionEntity 的子类或服务端在游戏初始化时设置。不在 dbf 中。

### 生命周期

- **写入**：在关卡创建时由服务端或 MissionEntity 初始化设置
- **读取**：在 `NotifyOfGameOver` 回调中每次游戏结束时检查一次（`GetTag(GAME_TAG.PHASED_RESTART) == 1`）
- **变化**：对局期间不会变化。同一关卡的不同阶段之间此值可能保持为 1（支持连续多阶段），直到最终阶段切换为 0 以退出循环

## 代码引用

### PhasedMissionEntity.cs — `NotifyOfGameOver()`（行：8-17）

```csharp
public override void NotifyOfGameOver(TAG_PLAYSTATE gameResult)
{
    if (GameState.Get().GetGameEntity().GetTag(GAME_TAG.PHASED_RESTART) == 1)
    {
        this.PhaseComplete();
        GameState.Get().Restart();
        return;
    }
    base.NotifyOfGameOver(gameResult);
}
```

唯一的代码引用。在 `PhasedMissionEntity`（继承自 `MissionEntity`）中重写了游戏结束通知——拦截正常的游戏结束流程，代之以阶段完成 + 重新开始。

### PhasedMissionEntity.cs — `PhaseComplete()`（行：20-30）

```csharp
public virtual void PhaseComplete()
{
    this.m_screenEffectsHandle = new ScreenEffectsHandle(this);
    this.m_screenEffectsHandle.StartEffect(ScreenEffectParameters.DesaturatePerspective, null);
    GameObject gameObject = AssetLoader.Get().InstantiatePrefab(this.m_PopupPrefabNameAndGUID, AssetLoadingOptions.IgnorePrefabPosition);
    UberText[] componentsInChildren = gameObject.GetComponentsInChildren<UberText>();
    for (int i = 0; i < componentsInChildren.Length; i++)
    {
        componentsInChildren[i].SetText(GameStrings.Get(this.m_PopupText));
    }
    // ...
}
```

阶段完成时播放去饱和屏幕特效，并显示阶段完成弹窗（预制体中的 UberText 组件显示 `m_PopupText` 文本）。`m_PopupText` 和 `m_PopupPrefabNameAndGUID` 由子类定义具体内容。

## 关联 tag

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到其他 tag 与本 tag 有直接代码关联。

## 值语义

**类型**：数值（布尔语义）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常对局结束——游戏结束触发标准游戏结束流程 |
| 1 | 分段重启模式——游戏结束触发阶段完成弹窗，然后重新开始，不进入游戏结束流程 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 最终阶段完成后如何退出循环 | 客户端代码不可得——`PhasedMissionEntity` 基类的 `NotifyOfGameOver` 始终检查 tag==1，退出逻辑应在子类覆盖或服务端推送 tag=0 | 理论上有三种可能：子类覆盖 NotifyOfGameOver 跳过检查、服务端在最后一阶段推送 tag=0、或关卡配置中最后一阶段不设置此 tag |
| 2 | `GameState.Get().Restart()` 的具体行为——是全新对局还是保留部分状态（血量、手牌、随从等） | `Restart()` 方法的实现不在本次代码引用范围内 | 直接影响对"分段重启"机制的理解——如果保留状态则是对局内阶段切换，如果完全重置则是新对局 |
| 3 | PhasedMissionEntity 的具体子类及各自使用的阶段弹窗文本/特效 | `m_PopupText` 和 `m_PopupPrefabNameAndGUID` 是 virtual 成员，由子类定义。本次搜索范围为 coordinator 指定的 1 个文件（PhasedMissionEntity.cs），未展开到子类 | 子类的数量和具体配置会影响对此机制使用范围的理解 |
