# NUM_TURNS_LAST_AFFECTED_BY (3464)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
> Blue circle 客户端可验证

## 机制

此 tag 记录一个玩家在额外回合（extra turn）系统中"上一次被影响的实体 ID"。在 `ExtraTurnSpellConfig.GetSpell()` 中，根据当前玩家是友方还是敌方，读取该方玩家的此 tag 值作为实体 ID，然后用这个实体去查询 `EXTRA_TURNS_SPELL_OVERRIDE` tag 来决定播放哪个额外回合 spell 动画。

具体流程：
1. 取当前玩家（友方或敌方）的 `NUM_TURNS_LAST_AFFECTED_BY` 值
2. 用这个值作为实体 ID，在 GameState 中查找对应实体
3. 从实体读取 `EXTRA_TURNS_SPELL_OVERRIDE` 来确定 spell 类型
4. 从 `ExtraTurnSpellTable` 中查找匹配的 spell 配置（含友方/敌方各自的 spell 预制件名）

### 值的来源

dbf 无记录。推测由服务端在额外回合触发时写入——存储"是谁触发了这个额外回合"。客户端仅读取。

### 生命周期

对局中由服务端在额外回合开始时写入玩家实体。客户端在显示额外回合视觉特效（spell）时读取一次，用于确定播放哪个动画。

## 代码引用

### ExtraTurnSpellConfig.cs — `GetSpell()`（行：44-49）

```csharp
public Spell GetSpell(bool isFriendly = true)
{
    int tag = (isFriendly ? GameState.Get().GetFriendlySidePlayer() : GameState.Get().GetOpposingPlayer()).GetTag(GAME_TAG.NUM_TURNS_LAST_AFFECTED_BY);
    Entity entity = GameState.Get().GetEntity(tag);
    ExtraTurnSpellType type = (ExtraTurnSpellType)((entity != null) ? entity.GetTag(GAME_TAG.EXTRA_TURNS_SPELL_OVERRIDE) : 0);
    ExtraTurnSpellTableEntry extraTurnSpellTableEntry;
    if (!this.TryGetEntry(type, out extraTurnSpellTableEntry))
```

根据 `isFriendly` 参数选择读取友方或敌方玩家的 `NUM_TURNS_LAST_AFFECTED_BY` tag。该 tag 的值是一个实体 ID，用来查找触发额外回合的源实体。然后在源实体上读取 `EXTRA_TURNS_SPELL_OVERRIDE` 获取 spell 类型枚举值。

### GAME_TAG.cs — 枚举定义（行：973）

```csharp
NUM_TURNS_LAST_AFFECTED_BY = 3464,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXTRA_TURNS_SPELL_OVERRIDE | 3465 | 下游 tag——从 NUM_TURNS_LAST_AFFECTED_BY 找到的实体上读取，决定额外回合 spell 类型 |

## 值语义

**类型**：实体 ID（整数引用）

| 值 | 含义 |
|----|------|
| 0 | 未被额外回合影响（或无额外回合生效中） |
| N（>0） | 上次影响此玩家的额外回合源实体 ID——用于查找是哪个实体触发了额外回合 |

### dbf 记录

无 dbf 记录——纯运行时 tag。
