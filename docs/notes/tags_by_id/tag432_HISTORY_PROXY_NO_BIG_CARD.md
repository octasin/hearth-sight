# HISTORY_PROXY_NO_BIG_CARD (432)

## 机制

历史代理不显示大卡——配合 HISTORY_PROXY (54) 使用，控制 PowerProcessor 在创建历史记录 tile 时是否同时生成大卡预览（鼠标悬停时展示的大尺寸卡牌）。

### 与 HISTORY_PROXY 的配合

当实体带有 HISTORY_PROXY 时，PowerProcessor 会创建一个"代理"历史 tile（以 HISTORY_PROXY 指向的实体身份出现）。正常情况下，代理 tile 同时附加大卡预览。但若此实体同时带有 HISTORY_PROXY_NO_BIG_CARD：

1. PowerProcessor 仍然创建历史 tile（CreatePlayedTile）
2. **跳过** `CreateTriggeredBigCard` 调用——不生成大卡预览
3. 跳过 `SetHistoryBlockingTaskList`（大卡阻塞任务列表）

这使得某些效果可以在历史记录中显示为"某卡牌被使用"但不提供大卡详情。

### 值的来源

运行时由效果逻辑设定。CARD_TAG 中无记录（0 条）。

### 生命周期

与 HISTORY_PROXY 效果同生命周期——HISTORY_PROXY 被设置时同时检查此标记。

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
HISTORY_PROXY_NO_BIG_CARD = 432,
```

### PowerProcessor.cs — 代理历史 tile 创建时检查
```csharp
if (sourceEntity3.HasTag(GAME_TAG.HISTORY_PROXY))
{
    global::Entity entity6 = GameState.Get().GetEntity(
        sourceEntity3.GetTag(GAME_TAG.HISTORY_PROXY));
    HistoryManager.Get().CreatePlayedTile(entity6, null, null);
    if (sourceEntity3.GetController() != GameState.Get().GetFriendlySidePlayer() 
        || !sourceEntity3.HasTag(GAME_TAG.HISTORY_PROXY_NO_BIG_CARD))
    {
        this.SetHistoryBlockingTaskList();
        HistoryManager.Get().CreateTriggeredBigCard(entity6, 
            new HistoryManager.BigCardStartedCallback(this.OnBigCardStarted), 
            new HistoryManager.BigCardFinishedCallback(this.OnBigCardFinished), 
            false, false);
    }
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HISTORY_PROXY | 54 | 历史代理——HISTORY_PROXY_NO_BIG_CARD 是其附属 UI 控制标记 |
| CREATOR | 61 | 创建者——历史 tile 中常用作代理身份来源 |
| DISPLAYED_CREATOR | 385 | UI 显示创建者——历史 tile 显示逻辑相关 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常显示大卡预览 |
| 1 | 历史代理不生成大卡预览（仅显示 tile） |

CARD_TAG 中无记录。

## 未确认汇总

无。PowerProcessor.cs 中的代码完整描述了 tag 的消费端行为。
