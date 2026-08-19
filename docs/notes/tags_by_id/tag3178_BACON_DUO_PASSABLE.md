# BACON_DUO_PASSABLE (3178)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 标记 Battlegrounds Duos（双打）模式中可以"传递"给队友的卡牌。在双打模式中，玩家可以通过"传递"（Pass）机制将手中的卡牌转移给队友——这是双打的核心合作机制之一（从名称和游戏上下文推断）。持有此 tag 的实体是可传递的候选对象。

客户端的消费分布在两个层面：

1. **实体状态层**（Entity.cs / EntityBase.cs）：tag 变更时更新实体的实时属性 `m_realTimeBaconDuoPassable`（`SetRealTimeBaconDuoPassable` 将 tag 值直接赋给此字段）；`IsPassable()` 方法供游戏逻辑查询"这个实体是否可以传递"。
2. **网络选项层**（Network.cs）：在手牌操作选项（Deck Action Option）中，将 `BACON_DUO_PASSABLE` 与 `TRADEABLE`、`FORGE`、`PREPARE` 列为一组——它们都是"手牌卡牌可执行的额外操作关键词"。这意味着传递（Pass）被视为一种与交易（Tradeable）、锻造（Forge）、备战（Prepare）同级别的关键词操作。

tag 的值（是否为 passable）由服务端决定，具体规则（哪些卡牌在什么条件下可传递）未在客户端代码中暴露。

### 值的来源

值由服务端设置，通过 tag change 消息同步到客户端。dbf 中无静态配置记录——纯运行时 tag，推测由服务端根据卡牌属性和双打对局状态动态写入。

### 生命周期

服务端设置此 tag 后，客户端在以下场景读取：
- **初始化**：`Entity.InitRealTimeValues()` 遍历 tag 列表，匹配后将值设入 `m_realTimeBaconDuoPassable`
- **运行时变更**：`Entity.OnRealTimeTagChanged()` 收到 tag change 时将新值设入 `m_realTimeBaconDuoPassable`
- **卡牌操作查询**：`EntityBase.IsPassable()` 供 UI/游戏逻辑判断实体是否可传递
- **网络选项处理**：`Network.Options.Option.IsDeckActionOption()` 判断手牌选项是否为"传递"操作

对局中此 tag 是否会变化（如传递后清除）无法从客户端确认。

## 代码引用

### Entity.cs — `OnRealTimeTagChanged()`（方法签名行 123，相关分支行 446-452）

```csharp
public virtual void OnRealTimeTagChanged(Network.HistTagChange change)
{
    GAME_TAG tag = (GAME_TAG)change.Tag;
    // ... 大量其他 tag 的 switch/if 分支 ...
    switch (tag)
    {
    case GAME_TAG.TITAN_ABILITY_USED_1:
        this.SetRealTimeTitanAbilityUsed1(change.Value);
        return;
    case GAME_TAG.TITAN_ABILITY_USED_2:
        this.SetRealTimeTitanAbilityUsed2(change.Value);
        return;
    case GAME_TAG.TITAN_ABILITY_USED_3:
        this.SetRealTimeTitanAbilityUsed3(change.Value);
        return;
    default:
        if (tag != GAME_TAG.BACON_DUO_PASSABLE)
        {
            return;
        }
        this.SetRealTimeBaconDuoPassable(change.Value);
        return;
    }
}
```

收到 tag change 消息时，在 TITAN_ABILITY_USED 系列之后、落到 default 分支时精确匹配 `BACON_DUO_PASSABLE`，调用 `SetRealTimeBaconDuoPassable()` 更新实体的实时属性。

### Entity.cs — `InitRealTimeValues()`（方法签名行 2823，相关分支行 3002-3007）

```csharp
public virtual void InitRealTimeValues(List<Network.Entity.Tag> tags)
{
    // ... 遍历 tags 列表，逐个处理; name 来自 tag.Name ...
    switch (name)
    {
    case GAME_TAG.TITAN_ABILITY_USED_1:
        this.SetRealTimeTitanAbilityUsed1(tag.Value);
        continue;
    case GAME_TAG.TITAN_ABILITY_USED_2:
        this.SetRealTimeTitanAbilityUsed2(tag.Value);
        continue;
    case GAME_TAG.TITAN_ABILITY_USED_3:
        this.SetRealTimeTitanAbilityUsed3(tag.Value);
        continue;
    default:
        if (name != GAME_TAG.BACON_DUO_PASSABLE)
        {
            continue;
        }
        this.SetRealTimeBaconDuoPassable(tag.Value);
        continue;
    }
}
```

实体初始化时遍历全部 tag 列表，在 TITAN_ABILITY_USED 系列之后、落到 default 分支时匹配 `BACON_DUO_PASSABLE`。

### Entity.cs — `SetRealTimeBaconDuoPassable()`（行：3416-3419）

```csharp
public void SetRealTimeBaconDuoPassable(int baconDuoPassable)
{
    this.m_realTimeBaconDuoPassable = baconDuoPassable;
}
```

简单的 setter——将 tag 值赋给 `m_realTimeBaconDuoPassable` 实例字段，无额外副作用。

### EntityBase.cs — `IsPassable()`（行：1246-1249）

```csharp
public bool IsPassable()
{
    return this.HasTag(GAME_TAG.BACON_DUO_PASSABLE);
}
```

简洁的封装方法，供游戏逻辑和 UI 层查询实体是否可传递。此方法位于 `EntityBase`（Entity 的基类），说明此查询可能在更广泛的上下文（不仅仅是战斗中的 Entity）中使用。

### Network.cs — `IsDeckActionOption()`（行：12201-12205）

```csharp
public bool IsDeckActionOption()
{
    GAME_TAG powerKeyword = this.PowerKeyword;
    return powerKeyword == GAME_TAG.TRADEABLE || powerKeyword == GAME_TAG.FORGE || powerKeyword == GAME_TAG.PREPARE || powerKeyword == GAME_TAG.BACON_DUO_PASSABLE;
}
```

在网络层的手牌选项处理中，`BACON_DUO_PASSABLE` 与 `TRADEABLE`、`FORGE`、`PREPARE` 被归为同一组"手牌额外操作关键词"。当网络选项的 `PowerKeyword` 为其中任意一个时，该选项被视为一个 deck action（手牌操作）。

### GAME_TAG.cs — 枚举定义（行：1631）

```csharp
BACON_DUO_PASSABLE = 3178,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TRADEABLE | 1720 | 同组关键词，`IsDeckActionOption()` 中并列的手牌额外操作 |
| FORGE | 2785 | 同组关键词，`IsDeckActionOption()` 中并列的手牌额外操作 |
| PREPARE | 4354 | 同组关键词，`IsDeckActionOption()` 中并列；`EntityBase` 中有对应的 `IsPrepareable()` 方法，与 `IsPassable()` 对称 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 当前实体不可传递 |
| 1 | 当前实体可传递给队友（在双打模式中） |
