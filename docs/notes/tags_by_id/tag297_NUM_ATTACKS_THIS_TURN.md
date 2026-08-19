# NUM_ATTACKS_THIS_TURN (297)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

NUM_ATTACKS_THIS_TURN 是挂在随从实体上的计数器 tag，记录该实体在当前回合中已攻击的次数。推测随从每攻击一次，服务端递增此值。客户端通过 `GetNumAttacksThisTurn()` 封装读取。

从代码模式推断：当 NUM_ATTACKS_THIS_TURN > 0 时，随从被视为"已攻击"，不可再次攻击（普通随从攻击上限 = 1）。推测风怒（Windfury）等效果可通过提高允许的攻击次数上限来绕过此限制——此交互未在客户端代码中直接展示。

客户端消费代码有两处：
- EntityBase.GetNumAttacksThisTurn() —— 通用读取方法
- Tutorial_Fight_001 —— 新手教程中使用此值判断随从是否攻击过来决定动画状态（已攻击→播放 BIRTH 动画代替 IDLE）

写入方未在客户端代码中——攻击计数由服务端在每次攻击结算后递增。

### 值的来源

服务端写入。每次随从执行攻击动作后，服务端递增此值。dbf 无记录（纯运行时 tag）。

### 生命周期

随从进场时初始值为 0。推测每次攻击后服务端递增。回合结束时推测重置为 0（客户端代码未展示此重置——由服务端控制）。某些卡牌效果（如风怒、超级风怒）可能影响重置逻辑或攻击上限。

## 代码引用

### EntityBase.cs — `GetNumAttacksThisTurn()`（行：696-699）
```csharp
public int GetNumAttacksThisTurn()
{
    return this.GetTag(GAME_TAG.NUM_ATTACKS_THIS_TURN);
}
```
实体基类上的攻击次数读取封装——与 `GetNumTurnsInPlay()` 相邻定义，是公共读取接口。

### Tutorial_Fight_001.cs — `NotifyOfTargetModeCancelled()`（行：242-254）
```csharp
public override void NotifyOfTargetModeCancelled()
{
    int tag = base.GetTag(GAME_TAG.TURN);
    if (this.m_entityinTargetMode != null)
    {
        int tag2 = this.m_entityinTargetMode.GetTag(GAME_TAG.NUM_ATTACKS_THIS_TURN);
        if (this.m_entityinTargetMode.IsMinion() && tag2 <= 0)
        {
            this.ChangeAnimationStateForTutorial(this.m_entityinTargetMode,
                this.m_entityinTargetMode.GetCardId(), tag,
                this.m_entityinTargetMode.GetZone(), SpellStateType.BIRTH);
            return;
        }
        this.ChangeAnimationStateForTutorial(this.m_entityinTargetMode,
            this.m_entityinTargetMode.GetCardId(), tag,
            this.m_entityinTargetMode.GetZone(), SpellStateType.BIRTH);
    }
}
```
新手教程中的目标模式取消处理——读取目标随从的 NUM_ATTACKS_THIS_TURN，用于区分动画状态。当随从尚未攻击（≤ 0）时执行额外检查（IsMinion），但仍归于 BIRTH 动画。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_TURNS_IN_PLAY | 267 | GetNumAttacksThisTurn() 与 GetNumTurnsInPlay() 在 EntityBase 中相邻定义——两者都是回合级计数器 |
| WINDFURY | 210 | 推测——风怒允许随从每回合攻击 2 次，与 NUM_ATTACKS_THIS_TURN 的攻击次数限制直接交互 |
| TURN | 20 | Tutorial_Fight_001 中与 NUM_ATTACKS_THIS_TURN 联合读取——TURN 用于确定当前回合数 |

## 值语义

**类型**：整数（≥ 0）。0 = 本回合尚未攻击；1 = 已攻击 1 次（普通随从的攻击上限）；≥ 2 = 已攻击多次（需风怒等效果支持）。
