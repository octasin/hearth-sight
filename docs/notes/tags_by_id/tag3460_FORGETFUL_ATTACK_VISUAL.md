# FORGETFUL_ATTACK_VISUAL (3460)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记一个攻击者（attacker）是"遗忘"（Forgetful）的，从而在目标选择时将瞄准十字线（reticle）显示为问号（QuestionMark）样式，隐藏实际攻击目标。

客户端唯一消费点在 `TargetReticleManager.UpdateArrow()`：在确定用哪种瞄准十字线类型时，检查攻击来源实体是否有 FORGETFUL、FORGETFUL_ATTACK_VISUAL 或游戏实体是否有 ALL_TARGETS_RANDOM。三个条件满足任一即使用问号十字线——表示攻击目标不可见或随机。

FORGETFUL 关键字（389）代表"忘记攻击目标"的游戏机制（如随从攻击随机敌人），而 FORGETFUL_ATTACK_VISUAL（3460）是其视觉表现版本——专门控制瞄准十字线的纯视觉效果，不影响实际攻击目标的随机选择逻辑。

### 值的来源

dbf 无记录——纯运行时 tag。推测由服务端在有 Forgetful 机制的实体上进行攻击时设置，客户端仅读取用于视觉反馈。

### 生命周期

对局中由服务端在攻击声明时设置。客户端在显示攻击箭头时读取一次（瞄准十字线初始化时刻）。

## 代码引用

### TargetReticleManager.cs — `UpdateArrow()`（行：181-184）

```csharp
if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALL_TARGETS_RANDOM) || sourceEntity.HasTag(GAME_TAG.FORGETFUL) || sourceEntity.HasTag(GAME_TAG.FORGETFUL_ATTACK_VISUAL))
{
    this.m_reticleType = TARGET_RETICLE_TYPE.QuestionMark;
}
```

攻击箭头更新时确定瞄准十字线类型。FORGETFUL 和 FORGETFUL_ATTACK_VISUAL 是两个并列的触发条件——拥有任一即使用问号十字线。如果都不满足，则依次检查 TARGETING_ARROW_TYPE 和卡牌的 play spell 配置。

### GAME_TAG.cs — 枚举定义（行：1191）

```csharp
FORGETFUL_ATTACK_VISUAL = 3460,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGETFUL | 389 | 同一 if 条件中并列检查的姐妹 tag——Forgetful 机制本体。GAME_TAG.cs 行 1189（隐式赋值） |
| ALL_TARGETS_RANDOM | 477 | 同一 if 条件中的前置检查——全局随机目标模式，触发相同的问号十字线 |
| TARGETING_ARROW_TYPE | 2108 | 优先级链中的备选方案——FORGETFUL 检查通过后不再检查此 tag |

## 值语义

**类型**：布尔（从代码推断——`HasTag` 检查返回 bool）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 不隐藏攻击目标——正常显示瞄准十字线 |
| 1 | 隐藏攻击目标视觉——显示问号十字线 |

### dbf 记录

无 dbf 记录——纯运行时 tag。
