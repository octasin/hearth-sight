# BACON_HERO_CAN_BE_DRAFTED (1491)

## 机制

控制酒馆战棋英雄是否可被选取（draft）。此 tag 值为 1 表示英雄出现在战棋英雄选择池中。客户端在两个地方消费此 tag：(1) 判断英雄的轮换状态（Active/Preview/Resting），(2) 判断一张卡牌是否属于战棋池（与 `IS_BACON_POOL_MINION` 并列，满足任一即视为在池中）。

tag 值仅来自 dbf 静态数据。当前版本有 119 张卡牌设置了此 tag，全部值为 1。

### 值的来源

dbf 静态数据。所有记录值均为 1（布尔语义：可被选取）。

### 生命周期

对局开始时随 cardDef 加载，在需要判断英雄池或轮换状态时读取，不写入。客户端代码中均为 `HasTag` / `GetCardTagValue` 只读查询。在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未发现此 tag 的 `SetTag` 调用。

## 代码引用

### BaconHeroSkinUtils.cs — `GetBattleGroundsHeroRotationType()`（行：134-145）

```csharp
public static BaconHeroSkinUtils.RotationType GetBattleGroundsHeroRotationType(
    CardDbfRecord cardRecord, EntityDef cardDef)
{
    if (!cardDef.HasTag(GAME_TAG.BACON_HERO_CAN_BE_DRAFTED)
        || !EventTimingManager.Get().IsEventActive(cardRecord.BattlegroundsActiveEvent))
    {
        return BaconHeroSkinUtils.RotationType.Resting;
    }
    if (EventTimingManager.Get().IsEventActive(cardRecord.BattlegroundsEarlyAccessEvent))
    {
        return BaconHeroSkinUtils.RotationType.Preview;
    }
    return BaconHeroSkinUtils.RotationType.Active;
}
```

英雄轮换类型判定（有 tag 是先决条件）：
- 缺少 tag 或活动事件未激活 → **Resting**（休息中，不出现在选池）
- 有 tag + 活动事件激活 + 抢先体验事件激活 → **Preview**（预览）
- 有 tag + 活动事件激活 + 无抢先体验 → **Active**（活跃，可选）

### GameUtils.cs — `IsCardInBattlegroundsPool()`（行：75-78）

```csharp
public static bool IsCardInBattlegroundsPool(string cardId)
{
    return GameUtils.GetCardTagValue(cardId, GAME_TAG.IS_BACON_POOL_MINION) == 1
        || GameUtils.GetCardTagValue(cardId, GAME_TAG.BACON_HERO_CAN_BE_DRAFTED) == 1;
}
```

判断一张卡牌是否出现在酒馆战棋池中。满足以下任一条件即可：
- `IS_BACON_POOL_MINION` tag 值为 1（战棋随从池）
- `BACON_HERO_CAN_BE_DRAFTED` tag 值为 1（战棋英雄池）

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IS_BACON_POOL_MINION | 1456 | 并列条件（OR），共同决定是否在战棋池中 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 不存在 | 英雄不可被选取 |
| 1 | 英雄可被选取（出现在战棋英雄选择池中） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 119 张设置了此 tag 的卡牌具体是哪些英雄 | CARD_TAG 仅返回 cardId，未关联卡牌名称 | `_query_card_tag.py --all` 已返回完整列表（119 条），可通过 cardId 查询卡牌名 |
| 2 | Preview 状态下英雄的可见性和可选性——Preview 英雄是否出现在选池中，与 Active 有何区别 | 客户端代码仅区分了三态判定逻辑，不定义各状态的具体 UI 行为 | Preview 由 `BattlegroundsEarlyAccessEvent` 控制；Active 由 `BattlegroundsActiveEvent` 控制 |
| 3 | `BattlegroundsActiveEvent` 与 `BattlegroundsEarlyAccessEvent` 的区别——两者分别对应什么游戏事件/赛季阶段 | 事件 ID 和触发条件在客户端 C# 中由 `EventTimingManager` 管理，具体事件定义可能在服务端或 dbf 配置中 | 无 |
