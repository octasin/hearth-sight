# CANT_BE_TARGETED_BY_SPELLS (311)

> **Tier 1** 🔵 | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site | depth: standard
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

CANT_BE_TARGETED_BY_SPELLS 标记一个实体是否**不能被法术指定为目标**。这是一个运行时防御性标签——卡牌/英雄可以正常被随从攻击和英雄技能影响，但无法被对手的法术牌点选。

客户端通过 `CanBeTargetedBySpells()` 方法（EntityBase.cs）读取此 tag：当 tag 值为 1 时，该实体从法术可选目标列表中排除。通常由随从的卡牌效果或 aura 动态赋予（如"无法成为法术或英雄技能的目标"）。

dbf 无任何记录——此 tag 不在卡牌静态数据中，全部由运行时 Power 脚本或服务端逻辑设置。值的写入方未在客户端代码中。

### 值的来源

纯运行时 tag，由服务端 Power 脚本或 aura 系统写入。客户端无 SetTag 调用。

### 生命周期

服务端在实体受相关效果影响时设置，效果结束后清除。客户端仅在判断目标合法性时读取。

## 代码引用

### EntityBase.cs — `CanBeTargetedBySpells()`（行：200-202）
```csharp
public bool CanBeTargetedBySpells()
{
	return !this.HasTag(GAME_TAG.CANT_BE_TARGETED_BY_SPELLS) && !this.HasTag(GAME_TAG.UNTOUCHABLE);
}
```
目标合法性判断——实体能被法术指定当且仅当**既没有** CANT_BE_TARGETED_BY_SPELLS **也没有** UNTOUCHABLE。两个 tag 任一为真即禁止法术目标选中。

### GAME_TAG.cs — 枚举定义（行：989）
```csharp
CANT_BE_TARGETED_BY_SPELLS = 311,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| UNTOUCHABLE | 448 | 同为 `CanBeTargetedBySpells()` 的否定条件——任一为真即屏蔽法术目标 |
| CANT_BE_TARGETED_BY_HERO_POWERS | 332 | 同模式——`CanBeTargetedByHeroPowers()` 中使用，屏蔽英雄技能目标 |

## 值语义

**类型**：布尔（存在性标记）

| 值 | 含义 |
|----|------|
| 0 | 可被法术指定为目标（默认） |
| 1 | 无法被法术指定为目标 |
