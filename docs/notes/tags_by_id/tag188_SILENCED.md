# SILENCED (188)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 1 record (CARD_TAG.json) | `_query_card_tag.py` → 1 card

## 机制

SILENCED 是一个布尔 tag，标记实体是否被沉默。沉默是炉石的核心机制——移除非"强化"关键字 tag 赋予的所有卡牌文本和增益效果。当卡牌被沉默后，SILENCED 设为 1。

客户端使用 SILENCED 的两个场景：1）`EntityBase.IsSilenced()` 封装方法供各处查询；2）RewindGameSpellController（时光倒流法术）将其列入优先级 tag 列表——在回滚游戏状态时，SILENCED 需要在其他效果 tag 之前恢复以确保沉默状态优先应用。

值由服务端写入。客户端没有 SetTag 调用（只读不写）。

### 值的来源

服务端在沉默效果执行时写入。dbf 中有 1 条 CARD_TAG 记录（cardId 114238, value=1）——某张卡牌出生即被沉默。

### 生命周期

沉默后设为 1，通常持续到实体离开战场或被复制。新复制/召唤的实体不会继承 SILENCED 状态。写入方由服务端控制。

## 代码引用

### EntityBase.cs — `IsSilenced()`（行：953-956）

```csharp
public bool IsSilenced()
{
    return this.HasTag(GAME_TAG.SILENCED);
}
```

简洁的封装方法，供 EntityBase 及其子类使用。HasTag 而非 GetTag 说明 SILENCED 是纯布尔标记——只关心有/无。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：185-208）

```csharp
private List<GAME_TAG> GetPriorityTagsList()
{
    List<GAME_TAG> list = new List<GAME_TAG>
    {
        GAME_TAG.ZONE,
        GAME_TAG.ZONE_POSITION,
        GAME_TAG.DAMAGE,
        GAME_TAG.HEALTH,
        GAME_TAG.ATK,
        GAME_TAG.SILENCED,
        GAME_TAG.IMMUNE,
        GAME_TAG.DIVINE_SHIELD,
        GAME_TAG.TAUNT,
        GAME_TAG.REBORN,
        GAME_TAG.DEATHRATTLE,
        GAME_TAG.LIFESTEAL,
        GAME_TAG.TRIGGER_VISUAL,
        GAME_TAG.POISONOUS,
        GAME_TAG.BATTLECRY,
        GAME_TAG.SPELLPOWER,
        GAME_TAG.RUSH,
        GAME_TAG.WINDFURY,
        GAME_TAG.ELUSIVE,
        GAME_TAG.CANT_BE_TARGETED_BY_HERO_POWERS,
```

时光倒流法术在回滚 tag 状态时，SILENCED 排在优先级列表的第 6 位（ZONE/ZONE_POSITION/DAMAGE/HEALTH/ATK 之后）——沉默状态必须在 keyword 效果 tag 之前恢复，确保回滚后实体状态一致。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEATHRATTLE | 217 | `HasDeathrattle()` 与 `IsSilenced()` 相邻定义——沉默后亡语不再生效 |
| IMMUNE | 240 | Rewind 优先级列表中与 SILENCED 相邻的防御性 keyword tag |
| DIVINE_SHIELD | 194 | 同 Rewind 优先级列表中的 keyword tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未沉默——卡牌文本和效果正常生效 |
| 1 | 已沉默——所有卡牌文本和增益效果被移除 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId 114238, value=1, isReferenceTag=1（引用 tag——值指向另一个 tag 而非直接数值） |
