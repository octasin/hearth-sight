# CREATED_BY_TWINSPELL (3432)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记一个实体是由 Twinspell（双生法术）机制生成的。当一张带有 Twinspell 关键字的法术打出后，会在手中生成一张复制——那个复制携带 CREATED_BY_TWINSPELL tag。

客户端唯一消费点在 `Card.GetSummonInSpellType()`：判断 spawning actor 的创建来源，从而选择对应的入场（summon-in）动画类型。优先级链为：CREATED_BY_MINIATURIZE → CREATED_BY_GIGANTIFY → CREATED_BY_TWINSPELL。

CREATED_BY_TWINSPELL 分支还额外检查了 `USE_FAST_ACTOR_TRANSITION_ANIMATIONS` tag——如果该 tag > 0，使用快速版 Twinspell summon-in 动画（`TWINSPELL_SUMMON_IN_FAST`），否则使用普通版（`TWINSPELL_SUMMON_IN`）。

值的来源：写入方未在客户端代码中——推测由服务端或 power 脚本在生成 Twinspell 复制时设置。dbf 中无记录，纯运行时 tag。

### 值的来源

dbf 无记录。推测由服务端在生成 Twinspell 复制时动态设置——客户端仅读取。

### 生命周期

对局中由服务端在生成 Twinspell 复制时设置。客户端在 summon-in 时读取一次（入场动画时刻），不重复读取。

## 代码引用

### Card.cs — `GetSummonInSpellType()`（行：4736-4747）

```csharp
if (spawningActor.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
{
    result = SpellType.MINIATURIZE_SUMMON_IN;
}
else if (spawningActor.HasTag(GAME_TAG.CREATED_BY_GIGANTIFY))
{
    result = SpellType.GIGANTIFY_SUMMON_IN;
}
else if (spawningActor.HasTag(GAME_TAG.CREATED_BY_TWINSPELL))
{
    result = ((GameState.Get().GetGameEntity().GetTag(GAME_TAG.USE_FAST_ACTOR_TRANSITION_ANIMATIONS) > 0) ? SpellType.TWINSPELL_SUMMON_IN_FAST : SpellType.TWINSPELL_SUMMON_IN);
}
else
{
    global::Entity entity = GameState.Get().GetEntity(this.m_entity.GetTag(GAME_TAG.CREATOR));
```

判断 `spawningActor`（正在被召唤入场的实体）的创建来源 tag，选择对应的 SpellType 动画。三个 CREATED_BY_* tag 按优先级 if-else 串联。Twinspell 是最后一个检查——如果有 MINIATURIZE 或 GIGANTIFY，它们先匹配。

### GAME_TAG.cs — 枚举定义（行：1405）

```csharp
CREATED_BY_TWINSPELL = 3432,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATED_BY_MINIATURIZE | 3433 | 同一方法中优先级最高的姐妹 tag——Miniaturize 创建来源。GAME_TAG.cs 行 1407 |
| CREATED_BY_GIGANTIFY | 3434 | 同一方法中优先级第二的姐妹 tag——Gigantify 创建来源。GAME_TAG.cs 行 1409 |
| USE_FAST_ACTOR_TRANSITION_ANIMATIONS | 1402 | 决定 Twinspell 动画是否使用快速版本的开关 tag |
| TWINSPELL | 1193 | Twinspell 关键字 tag——触发 Twinspell 机制的源 tag。推测与 CREATED_BY_TWINSPELL 配对：源卡牌有 TWINSPELL，生成的复制有 CREATED_BY_TWINSPELL |
| MINI | 3319 | Mini 关键字 tag——CREATED_BY_MINIATURIZE 对应的源机制 |
| GIGANTIC | 3400 | Gigantic 关键字 tag——CREATED_BY_GIGANTIFY 对应的源机制 |

## 值语义

**类型**：布尔（从代码推断——`HasTag` 检查返回 bool）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 实体并非由 Twinspell 机制创建 |
| 1 | 实体由 Twinspell 机制创建——使用 Twinspell summon-in 动画 |

### dbf 记录

无 dbf 记录——纯运行时 tag。
