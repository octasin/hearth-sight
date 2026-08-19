# HISTORY_PROXY (54)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag/GetTag 存在）

## 机制

HISTORY_PROXY 是一个实体引用 tag，用于历史记录（History）的代理显示。当一个实体拥有此 tag 时，其值是一个实体 ID——指向另一个应在对局历史中替代当前实体被展示的实体。

具体逻辑（PowerProcessor.cs）：在处理历史记录展示时，如果当前 block 的起始实体（source entity）拥有 HISTORY_PROXY tag，客户端会：
1. 读取 tag 值获取代理实体的 ID
2. 获取该代理实体
3. 用代理实体创建对局历史中的出牌记录（`CreatePlayedTile`）和触发大卡（`CreateTriggeredBigCard`），而非展示源实体本身

写入方由服务端控制——客户端仅读取此 tag 的值来控制历史记录的视觉呈现。dbf 无记录——纯运行时 tag。

## 代码引用

### PowerProcessor.cs — 历史记录代理显示（行 1354-1365）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/PowerProcessor.cs
else if (blockStart.ShowInHistory)                               // line 1354
{
    if (sourceEntity3.HasTag(GAME_TAG.HISTORY_PROXY))             // line 1356
    {
        global::Entity entity6 = GameState.Get().GetEntity(       // line 1358
            sourceEntity3.GetTag(GAME_TAG.HISTORY_PROXY));
        HistoryManager.Get().CreatePlayedTile(entity6, null, null); // line 1359
        if (sourceEntity3.GetController() !=                      // line 1360
            GameState.Get().GetFriendlySidePlayer() ||
            !sourceEntity3.HasTag(GAME_TAG.HISTORY_PROXY_NO_BIG_CARD))
        {
            this.SetHistoryBlockingTaskList();                    // line 1362
            HistoryManager.Get().CreateTriggeredBigCard(           // line 1363
                entity6,
                new HistoryManager.BigCardStartedCallback(this.OnBigCardStarted),
                new HistoryManager.BigCardFinishedCallback(this.OnBigCardFinished),
                false, false);
        }
    }
```

**消费模式**：
- `HasTag(GAME_TAG.HISTORY_PROXY)` — 检查实体是否有代理
- `GetTag(GAME_TAG.HISTORY_PROXY)` — 读取代理实体的 ID
- 获取的 entity6 被用于创建对局历史记录（`CreatePlayedTile` / `CreateTriggeredBigCard`）

### GAME_TAG.cs — 枚举定义（行 1241）

```csharp
HISTORY_PROXY = 54,
```

## 值语义

| 维度 | 说明 |
|------|------|
| 类型 | int（实体 ID） |
| 含义 | 指向另一个实体的 ID——该实体替代源实体在历史记录中被展示 |
| 写入方 | 服务端（客户端代码中未发现 SetTag 调用） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HISTORY_PROXY_NO_BIG_CARD | 432 | 同一代码块中使用——当源实体也有此 tag 时，跳过触发大卡的创建 |
