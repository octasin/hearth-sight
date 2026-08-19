# ATTACKING (38)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> depth: standard

## 机制

标记一个实体正在发起攻击。这是一个运行时布尔 tag，在攻击动作进行期间为 true，攻击结束后清除。

客户端唯一的消费点在死亡音效选择逻辑中：当两个随从互撞双亡时，通过检查 `ATTACKING` 和 `DEFENDING` 状态来判断谁是攻击方、谁是防御方，从而决定播放哪个随从的死亡音效。

值的来源由服务端在攻击结算过程中写入。dbf 无静态记录——纯运行时 tag。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：595）
```csharp
ATTACKING = 38,
```

### DeathSpellController.cs — `WasAttackedBy()`（行：99-102）

```csharp
private bool WasAttackedBy(Entity defender, Entity attacker)
{
    return attacker.HasTag(GAME_TAG.ATTACKING)
        && defender.HasTag(GAME_TAG.DEFENDING)
        && defender.GetTag(GAME_TAG.LAST_AFFECTED_BY) == attacker.GetEntityId();
}
```

此方法在双亡场景中判断"防御方是否被攻击方攻击了"。`ATTACKING` 与 `DEFENDING`(36)、`LAST_AFFECTED_BY`(18) 组合使用：攻击方必须同时满足三个条件（ATTACKING + DEFENDING + LAST_AFFECTED_BY 匹配），才能确认攻击-防御关系，进而决定死亡音效的选择。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEFENDING | 36 | 成对——ATTACKING 标记攻击方，DEFENDING 标记防御方。`WasAttackedBy` 中两者组合判断 |
| LAST_AFFECTED_BY | 18 | `WasAttackedBy` 中三者组合确认攻击关系 |
| RECENTLY_ARRIVED | 33 | 同属战斗状态 tag 组——RECENTLY_ARRIVED 控制能否攻击，ATTACKING 标记正在攻击 |

## 值语义

**类型**：布尔（从 HasTag 调用推断）

| 值 | 含义 |
|----|------|
| 0 | 未在攻击 |
| 1 | 正在攻击 |

## dbf 数据

dbf 无记录——纯运行时 tag，由服务端在攻击结算过程中写入。
