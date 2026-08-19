# AUTO_ATTACK (457)

## 机制

自动攻击——强制实体每回合对随机敌方目标发动攻击。拥有此 tag 的随从在回合中自动选择随机合法目标进行攻击，而非等待玩家手动操作。

### ReferencesAutoAttack 查询

`EntityBase.ReferencesAutoAttack()` 使用 `HasReferencedTag`（而非 `HasTag`）查询——这意味着 AUTO_ATTACK 可能通过附魔（enchantment）间接赋予，检查引用链而非实体自身的直接 tag。

### IsAsleep 排除自动攻击

`EntityBase.IsAsleep()` 判断中明确排除自动攻击实体：
- `!this.ReferencesAutoAttack()` — 有自动攻击能力的随从不显示睡眠 Zzz 动画
- 原因：这些随从会在回合中自动行动，显示睡眠状态会产生视觉误导

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 20 条记录——18 条为 `isReferenceTag=1`，全部 `tagValue=1`。主要用于冒险模式 Boss 和特殊自动攻击随从。

### 生命周期

- 对局开始：从 dbf 初始化
- 对局中：游戏逻辑在回合中自动触发攻击
- 客户端：IsAsleep() 检查以避免显示睡眠动画

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
AUTO_ATTACK = 457,
```

### EntityBase.cs — 查询自动攻击引用
```csharp
public bool ReferencesAutoAttack()
{
    return this.HasReferencedTag(GAME_TAG.AUTO_ATTACK);
}
```

### EntityBase.cs — IsAsleep 排除自动攻击
```csharp
public bool IsAsleep()
{
    return this.HasTag(GAME_TAG.SHOW_SLEEP_ZZZ_OVERRIDE) 
        || (this.GetNumTurnsInPlay() == 0 
            && this.GetNumAttacksThisTurn() == 0 
            && !this.HasCharge() 
            && !this.HasTag(GAME_TAG.NON_KEYWORD_CHARGE) 
            && !this.HasRush() 
            && !this.ReferencesAutoAttack()  // 自动攻击随从不显示睡眠
            && !this.HasTag(GAME_TAG.UNTOUCHABLE) 
            && !this.IsLocation() 
            && (GameState.Get() == null || GameState.Get().GetGameEntity() == null 
                || GameState.Get().GetBooleanGameOption(GameEntityOption.ALLOW_SLEEP_FX)) 
            && !this.IsTitan());
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CHARGE | 197 | 冲锋——IsAsleep 中与 AUTO_ATTACK 同一条件链，有冲锋的随从不显示睡眠 |
| RUSH | 791 | 突袭——IsAsleep 中与 AUTO_ATTACK 同一条件链 |
| NON_KEYWORD_CHARGE | 1080 | 非关键字冲锋——IsAsleep 中额外排除 |
| NUM_ATTACKS_THIS_TURN | 297 | 本回合攻击次数——IsAsleep 中也检查此值 |

## 值语义

**类型**：布尔（reference tag）

| 值 | 含义 |
|----|------|
| 0 | 正常——需手动攻击 |
| 1 | 自动攻击——每回合自动选择随机目标攻击 |

dbf 中 20 条记录，18 条为 isReferenceTag=1。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 自动攻击的服务端触发逻辑——哪个方法负责在回合中自动执行攻击 | 客户端仅查到 ReferencesAutoAttack 查询端和 IsAsleep UI 排除 | 可能由服务端 Power 处理 |
