# OVERLOAD_LOCKED (393)

## 机制

因过载被锁定的法力水晶数量——纯 UI 驱动标记，存储在 Player 实体上。OVERLOAD_LOCKED 与 OVERLOAD_OWED (296) 成对工作：OVERLOAD_OWED 是下回合实际扣除的水晶数（由过载卡牌效果设定），OVERLOAD_LOCKED 则驱动法力水晶 UI 显示为灰色/锁图标状态。

### 与 OVERLOAD_OWED 的关系

- **OVERLOAD_OWED (296)**：服务端结算——下回合可用水晶被扣减的实际数值
- **OVERLOAD_LOCKED (393)**：客户端 UI——水晶槽视觉锁定状态，值等于 OVERLOAD_OWED 但语义上侧重 UI 呈现

两者在 Player.cs 的 InitManaCrystalMgr() 中同时读取并分别传递给 ManaCrystalMgr：
- `MarkCrystalsOwedForOverload(tag4)` → 标记欠多少水晶
- `SetCrystalsLockedForOverload(tag5)` → 锁定对应数量水晶槽的 UI

### 值的来源

运行时由服务端设定，值来自 OVERLOAD_OWED 的同步。CARD_TAG 中无记录（0 条）——这是 Player 实体的运行时 tag，不属于卡牌定义数据。

### 生命周期

- 回合开始时服务端根据 OVERLOAD_OWED 值同步设置 OVERLOAD_LOCKED
- 客户端 OnFriendlyPlayerTagChanged 接收变更，驱动 ManaCrystalMgr 更新 UI
- 回合结束时与 OVERLOAD_OWED 一起清零

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
OVERLOAD_LOCKED = 393,
```

### Player.cs — 初始化水晶 UI 时读取
```csharp
int tag4 = base.GetTag(GAME_TAG.OVERLOAD_OWED);
int tag5 = base.GetTag(GAME_TAG.OVERLOAD_LOCKED);
ManaCrystalMgr.Get().MarkCrystalsOwedForOverload(tag4);
ManaCrystalMgr.Get().SetCrystalsLockedForOverload(tag5);
```

### Player.cs — tag 变更监听中跳过（纯 UI tag，不触发 gameplay 处理）
```csharp
if (tag != GAME_TAG.OVERLOAD_LOCKED)
{
    if (tag != GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS)
    {
        return;
    }
    // ... handle CURRENT_HEROPOWER_DAMAGE_BONUS
}
```

### InputManager.cs — 过载锁定的 tooltip 显示
```csharp
int num = (friendlySidePlayer != null) ? friendlySidePlayer.GetTag(GAME_TAG.OVERLOAD_LOCKED) : 0;
int num2 = (friendlySidePlayer != null) ? friendlySidePlayer.GetTag(GAME_TAG.OVERLOAD_OWED) : 0;
if (num > 0)
{
    headline = GameStrings.Format("GAMEPLAY_TOOLTIP_MANA_LOCKED_HEADLINE", ...);
    description = GameStrings.Format("GAMEPLAY_TOOLTIP_MANA_LOCKED_DESCRIPTION", ...);
}
```

### ManaCrystalMgr.cs — 执行水晶锁定
```csharp
public void SetCrystalsLockedForOverload(int numCrystals)
{
    base.StartCoroutine(this.WaitForCrystalsToLoadThenLockThem(numCrystals));
}
// 协程中逐个调用 m_permanentCrystals[i].PayOverload()
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERLOAD_OWED | 296 | 过载欠款——服务端实际扣减值，OVERLOAD_LOCKED 的数值来源 |
| RESOURCES_USED | 175 | 已用水晶——与过载共同决定下回合可用水晶 |
| TEMP_RESOURCES | 212 | 临时法力水晶——与过载共用 InitManaCrystalMgr 更新路径 |
| NUM_TURNS_LEFT | 273 | 剩余回合——同一 OnFriendlyPlayerTagChanged 监听分支配 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无过载锁定（正常） |
| 1-N | 锁定 N 个法力水晶（UI 显示为灰色/锁图标） |

CARD_TAG 中无记录。

## 未确认汇总

无。OVERLOAD_LOCKED 的代码路径在 Player.cs → ManaCrystalMgr.cs 链条中完整可追踪。
