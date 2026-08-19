# CANT_TRIGGER_DEATHRATTLE (1831)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

阻止随从触发亡语（Deathrattle）效果。当实体拥有此 tag 时，客户端的亡语死亡动画（DEATHRATTLE_DEATH 法术特效）被跳过——随从死亡时不会播放亡语触发的视觉特效。

客户端通过 `Entity.IsDeathrattleDisabled()` 方法查询此 tag，该方法被 Card.cs 的 `HandlePlayActorDeath()` 调用。在随从死亡处理流程中，若该随从有亡语但此 tag 存在，则亡语死亡特效被抑制。此外 `CardDef.m_SuppressDeathrattleDeath` 也可独立抑制此特效——两者是并列的抑制条件。

此 tag 本身不阻止亡语的游戏逻辑效果（如召唤随从、造成伤害）——那些由服务端 power 脚本控制。客户端层面仅影响死亡动画的播放。

### 值的来源

dbf 无记录——纯运行时 tag。写入方未在客户端代码中，推测由服务端在对局中根据 aura 或效果设置。

### 生命周期

对局中由服务端写入。客户端在实体死亡时读取。对局中可能随光环效果变化。

## 代码引用

### Entity.cs — `IsDeathrattleDisabled()`（行：2489-2492）

```csharp
public bool IsDeathrattleDisabled()
{
    return base.HasTag(GAME_TAG.CANT_TRIGGER_DEATHRATTLE);
}
```

封装 HasTag 查询的便捷方法，供死亡处理流程调用。

### Card.cs — `HandlePlayActorDeath()`（行：10242-10252）

```csharp
private bool HandlePlayActorDeath(Actor oldActor)
{
    bool result = false;
    if (!this.m_cardDef.CardDef.m_SuppressDeathrattleDeath && this.m_entity.HasDeathrattle() && !this.m_entity.IsDeathrattleDisabled())
    {
        this.ActivateActorSpell(oldActor, SpellType.DEATHRATTLE_DEATH);
    }
    if (!this.m_cardDef.CardDef.m_SuppressDeathrattleDeath && this.m_entity.HasTag(GAME_TAG.REBORN))
    {
        this.ActivateActorSpell(oldActor, SpellType.REBORN_DEATH);
    }
    // ...
}
```

死亡 Actor 处理中，同时检查三个条件才播放亡语死亡特效：CardDef 未抑制 + 随从确实有亡语 + 亡语未被此 tag 禁用。在同一段逻辑中，重生（REBORN）死亡特效也有类似检查，但重生没有独立的禁用 tag。

### GAME_TAG.cs — 枚举定义（行：~3691）

```csharp
CANT_TRIGGER_DEATHRATTLE = 1831,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| REBORN | 1082 | 同代码块：HandlePlayActorDeath 中也处理 REBORN_DEATH 特效，但无独立禁用 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 亡语正常触发——死亡时播放 DEATHRATTLE_DEATH 特效 |
| 1 | 亡语被禁用——死亡时不播放亡语死亡特效 |
