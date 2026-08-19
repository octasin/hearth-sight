# PREDAMAGE (318)

> **Tier 1** 🔵 (客户端可验证) | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

PREDAMAGE 存储实体即将承受但尚未结算的伤害值。在计算实体当前生命值时，PREDAMAGE 与 DAMAGE 一起从 HEALTH 中扣除：`HEALTH - DAMAGE - PREDAMAGE`。

推测这是一个预伤害/pre-damage 缓冲——在伤害实际结算为 DAMAGE 之前，PREDAMAGE 先扣减显示的生命值，让 UI 在伤害动画播放期间提前反映即将变化的状态。PREDAMAGE 与 DAMAGE 的具体时序关系（是否先有 PREDAMAGE 再转为 DAMAGE，或两者独立加减）客户端代码中未暴露。

dbf 无记录，推测值由服务端在伤害流程中写入和清除。

### 值的来源

推测由服务端在伤害队列处理期间写入。客户端仅通过 `GetCurrentHealth()` 读取，不写入。

### 生命周期

推测在对局伤害事件处理期间写入，伤害结算完成后清零。具体写入和清除时机客户端代码中未暴露。

## 代码引用

### Entity.cs — `GetCurrentHealth()`（行：1756-1758）

```csharp
public int GetCurrentHealth()
{
    return base.GetTag(GAME_TAG.HEALTH) - base.GetTag(GAME_TAG.DAMAGE) - base.GetTag(GAME_TAG.PREDAMAGE);
}
```

PREDAMAGE 在计算当前生命值时与 DAMAGE 并列扣除。这确立了 PREDAMAGE 作为"待结算伤害"的角色——影响显示的生命值但不改变实际的 DAMAGE 计数。

### GAME_TAG.cs — 枚举定义（行：993 附近）

```csharp
PARENT_CARD = 316,
```

注：PREDAMAGE 枚举与 PARENT_CARD 在同一区域。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEALTH | 45 | 当前生命值的基数，PREDAMAGE 从中扣除 |
| DAMAGE | 44 | 已结算伤害，与 PREDAMAGE 共同决定当前生命值 |
| ARMOR | 292 | GetCurrentDefense() 在生命值基础上加护甲值 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无待结算伤害 |
| 正整数值 | 待结算的预伤害量 |

从 `GetCurrentHealth()` 公式中 PREDAMAGE 被减去的用法可知其为非负数值。具体值范围由服务端伤害队列决定。
