# CREATED_BY_GIGANTIFY (3434)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 3 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记一个实体是由 Gigantify（巨型化）机制生成的。当一张带有 Gigantify 的随从打出后，其生成的巨型复制携带 CREATED_BY_GIGANTIFY tag。

客户端消费在三个位置（均在 Card.cs 中）：

1. **`GetSummonInSpellType()`**（行 4740）：判断 spawning actor 的创建来源，选择 `GIGANTIFY_SUMMON_IN` 入场动画。此检查在优先级链中排第二——CREATED_BY_MINIATURIZE 优先，CREATED_BY_GIGANTIFY 次之，CREATED_BY_TWINSPELL 最后。

2. **creator 关联检查**（行 7014）：与 3433 对称——检查 creator 是否有 GIGANTIFY、当前实体**没有** CREATED_BY_GIGANTIFY，两个条件都满足时抑制 flag。

3. **另一路径的同样检查**（行 7683）：同样模式重复。

值与生命周期与 CREATED_BY_MINIATURIZE 完全对称，仅关联的源机制 tag 不同。

### 值的来源

dbf 无记录。推测由服务端在生成 Gigantify 复制时动态设置——客户端仅读取。

### 生命周期

对局中由服务端在生成复制时设置。客户端在 summon-in 时读取（动画选择）和 creator 关联检查时读取。

## 代码引用

### Card.cs — `GetSummonInSpellType()`（行：4740-4743）

```csharp
else if (spawningActor.HasTag(GAME_TAG.CREATED_BY_GIGANTIFY))
{
    result = SpellType.GIGANTIFY_SUMMON_IN;
}
```

优先级第二的 summon-in spell 判断。若没有 MINIATURIZE 但有 GIGANTIFY，选择 GIGANTIFY_SUMMON_IN 动画。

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

检查 creator 实体是否有 GIGANTIFY 而当前实体没有 CREATED_BY_GIGANTIFY——这种源-生成物不匹配的情况下抑制 flag。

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

与上一代码块相同逻辑的另一代码路径。

### GAME_TAG.cs — 枚举定义（行：1409）

```csharp
CREATED_BY_GIGANTIFY,
```

（紧随 CREATED_BY_MINIATURIZE，隐式赋值为 3434。）

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATED_BY_MINIATURIZE | 3433 | 同一优先级链中排位更高的姐妹 tag。GAME_TAG.cs 行 1407 |
| CREATED_BY_TWINSPELL | 3432 | 同一优先级链中排位第三。GAME_TAG.cs 行 1405 |
| GIGANTIFY | 3399 | 源机制 tag——打在原始卡牌上触发 Gigantify。creator 检查中使用。GAME_TAG.cs 行 2133 |
| MINIATURIZE | 3318 | 同代码块中的对称源机制 tag。GAME_TAG.cs 行 2117 |

## 值语义

**类型**：布尔（从代码推断——`HasTag` 检查返回 bool）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 实体并非由 Gigantify 机制创建 |
| 1 | 实体由 Gigantify 机制创建——使用 Gigantify summon-in 动画 |

### dbf 记录

无 dbf 记录——纯运行时 tag。
