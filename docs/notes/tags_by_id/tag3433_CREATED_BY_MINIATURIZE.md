# CREATED_BY_MINIATURIZE (3433)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 3 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记一个实体是由 Miniaturize（微缩化）机制生成的。当一张带有 Miniaturize 的随从打出后，其生成的微缩复制携带 CREATED_BY_MINIATURIZE tag。

客户端消费在三个位置（均在 Card.cs 中）：

1. **`GetSummonInSpellType()`**（行 4736）：判断 spawning actor 的创建来源，选择 `MINIATURIZE_SUMMON_IN` 入场动画类型。此检查在优先级链最高位——先于 CREATED_BY_GIGANTIFY 和 CREATED_BY_TWINSPELL。

2. **`SuppressSummonInVoiceoverIfNeeded()` 附近**（行 7010）：在决定是否抑制 summon-in 语音时，检查 creator 实体是否有 MINIATURIZE tag、且当前实体**没有** CREATED_BY_MINIATURIZE tag——两个条件都满足时才抑制（`flag = false`）。这说明若生成物正确携带了此 tag，则不抑制语音。

3. **另一个位置**（行 7679）：同样模式——在另一路径中检查 creator 的 MINIATURIZE 和实体的 CREATED_BY_MINIATURIZE 来决定 flag7 的状态。

值的来源：写入方未在客户端代码中——推测由服务端或 power 脚本在生成 Miniaturize 复制时设置。dbf 中无记录，纯运行时 tag。

### 值的来源

dbf 无记录。推测由服务端在生成 Miniaturize 复制时动态设置——客户端仅读取。

### 生命周期

对局中由服务端在生成复制时设置。客户端在 summon-in 时读取（动画选择）和 creator 关联检查时读取。

## 代码引用

### Card.cs — `GetSummonInSpellType()`（行：4736-4739）

```csharp
if (spawningActor.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
{
    result = SpellType.MINIATURIZE_SUMMON_IN;
}
```

优先级最高的 summon-in spell 类型判断。如果 spawning actor 携带此 tag，直接选择 MINIATURIZE_SUMMON_IN 动画。

### Card.cs — creator 关联检查（行：7008-7018）

```csharp
if (entity != null && entity.IsMinion())
{
    if (entity.HasTag(GAME_TAG.MINIATURIZE) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
    {
        flag = false;
    }
    if (entity.HasTag(GAME_TAG.GIGANTIFY) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_GIGANTIFY))
    {
        flag = false;
    }
}
```

检查 creator 实体是否有 MINIATURIZE tag 而当前实体**没有** CREATED_BY_MINIATURIZE——这种"有源无标记"的情况下抑制 flag。正常情况是源卡牌有 MINIATURIZE，生成的复制有 CREATED_BY_MINIATURIZE。

### Card.cs — 另一路径的同样检查（行：7677-7687）

```csharp
if (entity != null && entity.IsMinion())
{
    if (entity.HasTag(GAME_TAG.MINIATURIZE) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
    {
        flag7 = false;
    }
    if (entity.HasTag(GAME_TAG.GIGANTIFY) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_GIGANTIFY))
    {
        flag7 = false;
    }
}
```

与上一个代码块相同的模式，在另一个代码路径中（不同的方法/上下文）做同样的 creator-created 关系检查。

### GAME_TAG.cs — 枚举定义（行：1407）

```csharp
CREATED_BY_MINIATURIZE,
```

（紧随 CREATED_BY_TWINSPELL = 3432，隐式赋值为 3433。）

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATED_BY_GIGANTIFY | 3434 | 同一优先级链中紧随其后的姐妹 tag。GAME_TAG.cs 行 1409 |
| CREATED_BY_TWINSPELL | 3432 | 同一优先级链中第三位。GAME_TAG.cs 行 1405 |
| MINIATURIZE | 3318 | 源机制 tag——打在原始卡牌上触发 Miniaturize。creator 检查中使用。GAME_TAG.cs 行 2117 |
| GIGANTIFY | 3399 | 同代码块中的对称源机制 tag。GAME_TAG.cs 行 2133 |

## 值语义

**类型**：布尔（从代码推断——`HasTag` 检查返回 bool）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 实体并非由 Miniaturize 机制创建 |
| 1 | 实体由 Miniaturize 机制创建——使用 Miniaturize summon-in 动画 |

### dbf 记录

无 dbf 记录——纯运行时 tag。
