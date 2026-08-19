# EXTRA_TURNS_SPELL_OVERRIDE (3465)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 1 records (CARD_TAG.json) | `_query_card_tag.py` -> 1 cards
> Blue circle 客户端可验证

## 机制

此 tag 值是一个 `ExtraTurnSpellType` 枚举，决定触发额外回合（extra turn）时播放的视觉 spell（动画特效）类型。

在 `ExtraTurnSpellConfig.GetSpell()` 中，先从玩家实体读取 `NUM_TURNS_LAST_AFFECTED_BY` 找到触发额外回合的源实体，再从源实体读取 `EXTRA_TURNS_SPELL_OVERRIDE` 的值作为 `ExtraTurnSpellType` 枚举。然后通过 `TryGetEntry()` 从 `ExtraTurnSpellTable` 中查找匹配条目，最终返回对应的 spell——根据友方/敌方参数，使用不同的 spell 预制件（`m_friendlySpellPrefabName` vs `m_opponentSpellPrefabName`）。

如果实体不存在或此 tag 值为 0，则 spell 类型为默认值，查找不到匹配条目时返回 null——即无额外回合 spell。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——1 张卡牌带有此 tag。推测这张卡牌拥有自定义的额外回合动画特效。其余额外回合卡牌走默认 spell。

### 生命周期

卡牌在 dbf 中静态配置（或由服务端设置）。客户端在播放额外回合动画时读取。

## 代码引用

### ExtraTurnSpellConfig.cs — `GetSpell()`（行：44-54）

```csharp
public Spell GetSpell(bool isFriendly = true)
{
    int tag = (isFriendly ? GameState.Get().GetFriendlySidePlayer() : GameState.Get().GetOpposingPlayer()).GetTag(GAME_TAG.NUM_TURNS_LAST_AFFECTED_BY);
    Entity entity = GameState.Get().GetEntity(tag);
    ExtraTurnSpellType type = (ExtraTurnSpellType)((entity != null) ? entity.GetTag(GAME_TAG.EXTRA_TURNS_SPELL_OVERRIDE) : 0);
    ExtraTurnSpellTableEntry extraTurnSpellTableEntry;
    if (!this.TryGetEntry(type, out extraTurnSpellTableEntry))
    {
        return null;
    }
    string text = isFriendly ? extraTurnSpellTableEntry.m_friendlySpellPrefabName : extraTurnSpellTableEntry.m_opponentSpellPrefabName;
```

读取流程：玩家 NUM_TURNS 标签 → 找到源实体 → 读取 EXTRA_TURNS_SPELL_OVERRIDE 值 → 查表 → 返回对应 spell。entity 为 null 时 type=0（默认值），查表失败返回 null。

### GAME_TAG.cs — 枚举定义（行：1975）

```csharp
EXTRA_TURNS_SPELL_OVERRIDE = 3465,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_TURNS_LAST_AFFECTED_BY | 3464 | 上游 tag——存储在玩家实体上，指向拥有 EXTRA_TURNS_SPELL_OVERRIDE 的源实体 |

## 值语义

**类型**：枚举（ExtraTurnSpellType）

| 值 | 含义 |
|----|------|
| 0 | 默认——无特殊额外回合 spell，查表失败则无 spell |
| N（>0） | 对应 `ExtraTurnSpellType` 枚举值——查表获取对应的 spell 预制件 |

### dbf 记录

1 张卡牌在 CARD_TAG 中配置此 tag。其余额外回合卡牌不携带此 tag，走默认 spell。
