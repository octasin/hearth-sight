> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# HAS_BEEN_REBORN (1336)

## 机制

这是一个运行时 tag，标记一个随从已经触发过复生（Reborn）效果。复生是《炉石传说》的一个关键词：具有复生的随从在第一次死亡后会以 1 点生命值复活。此 tag 记录该随从是否已经消耗了这次复生机会。

客户端代码中的消费点在 `Card.GetBestSpawnSpell()` 方法中：当一个实体设置了此 tag，客户端会尝试使用 `REBORN_SPAWN` 法术特效来播放复生动画——即随从复活时播放的特殊视觉效果。

从名称"Has Been Reborn"（已经被复生）推断，此 tag 在复生事件发生后由服务端设置，用于：
1. 标记该随从的复生已被消耗，避免再次触发
2. 通知客户端播放对应的复生动画效果

### 值的来源

值的来源和写入方未在客户端代码中——客户端仅读取（HasTag）。推测由服务端在复生事件触发后将此 tag 设置到对应实体上。dbf 中无此 tag 的记录（纯运行时 tag）。

### 生命周期

推测在随从第一次死亡并触发复生时由服务端设置，对局期间保持为 1。客户端未发现 SetTag 写入调用和清除逻辑，写入方由服务端控制。

## 代码引用

### Card.cs — `GetBestSpawnSpell()`（行：1932）
```csharp
public ISpell GetBestSpawnSpell(out bool standard)
{
    standard = false;
    if (this.m_entity.HasTag(GAME_TAG.HAS_BEEN_REBORN))
    {
        Spell actorSpell = this.GetActorSpell(SpellType.REBORN_SPAWN, true);
        if (actorSpell != null)
        {
            return actorSpell;
        }
    }
    if (this.m_customSpawnSpellOverride != null)
    {
```
当实体有 HAS_BEEN_REBORN tag 时，优先返回 REBORN_SPAWN 类型的法术特效作为该实体的生成动画。如果 REBORN_SPAWN 法术存在，则直接返回；否则继续后续的备选逻辑（customSpawnSpellOverride 等）。

## 关联 tag

无明确关联 tag。此 tag 独立运作，仅与 SpellType.REBORN_SPAWN 法术特效类型间接关联。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 尚未触发复生（或该随从无复生关键词） |
| 1 | 已经触发过一次复生 |

值语义基于代码行为推断——代码仅做 HasTag 检查（存在性检查），因此 tag 表现为布尔语义。
