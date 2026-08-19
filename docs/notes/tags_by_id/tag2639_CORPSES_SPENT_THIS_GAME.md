# CORPSES_SPENT_THIS_GAME (2639)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

CORPSES_SPENT_THIS_GAME 追踪当前对局中已消耗的尸体数量。这是死亡骑士（Death Knight）职业资源系统（尸体机制）的消耗计数器，用于计算可用尸体数。

客户端在三处消费此 tag：

1. **Player.GetNumAvailableCorpses()**：尸体可用数计算——从 `CORPSES`（总获得尸体数）中减去 `CORPSES_SPENT_THIS_GAME`（已消耗尸体数），差值即为当前可用尸体数。若结果为负则返回 0
2. **Player.OnTagChanged 路由1**：tag 变更 switch 中 `tag == CORPSES || tag == CORPSES_SPENT_THIS_GAME` 时，调用 `CorpseCounter.UpdateTextAll()` 刷新尸体计数器 UI
3. **Player.OnTagChanged 路由2**：另一处路由中 `tag != GAME_TAG.CORPSES_SPENT_THIS_GAME` 作为分支条件

此 tag 与 `CORPSES` 紧密耦合——两者同时变化时刷新 UI。dbf 无记录（纯运行时 tag），由服务端在对局中动态维护（每次消耗尸体时递增）。客户端只读。

## 代码引用

### Player.cs — GetNumAvailableCorpses 尸体计算（行: 419-433）

```csharp
public int GetNumAvailableCorpses()
{
    if (this.GetHero() == null)
    {
        return 0;
    }
    int tag = base.GetTag(GAME_TAG.CORPSES);
    int tag2 = base.GetTag(GAME_TAG.CORPSES_SPENT_THIS_GAME);
    int num = tag - tag2;
    if (num >= 0)
    {
        return num;
    }
    return 0;
}
```

核心消费代码：可用尸体 = 总获得 - 已消耗。此 tag 在减法中作为减数。

### Player.cs — OnTagChanged UI 更新路由（行: 1788-1791）

```csharp
if (tag == GAME_TAG.CORPSES || tag == GAME_TAG.CORPSES_SPENT_THIS_GAME)
{
    CorpseCounter.UpdateTextAll();
    return;
}
```

当此 tag 或 CORPSES 变更时，刷新所有尸体计数器 UI。

### Player.cs — OnTagChanged 路由判断（行: 1684）

```csharp
if (tag != GAME_TAG.CORPSES_SPENT_THIS_GAME)
{
    if (tag != GAME_TAG.HERO_ATTACK_GIVEN_ADDITIONAL)
    {
        return;
    }
    goto IL_3E0;
}
```

tag 变更 switch 路由中以 `!=` 判断排除此 tag。

### GAME_TAG.cs — 枚举定义（行: 161-165）

```csharp
CARD_BACK_OVERRIDE = 2637,
CORPSES_SPENT_THIS_GAME = 2639,
```

## dbf 数据

无 dbf 记录——纯运行时 tag，由服务端动态维护。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CORPSES | 2186 | 同一代码路径中的配对 tag——CORPSES 是总获得数，CORPSES_SPENT_THIS_GAME 是消耗数，差值计算可用尸体 |

## 值语义

- 类型：整数（累加计数器）
- 对局中每次消耗尸体时递增
- 写入方推测在服务端（游戏逻辑在对局中动态更新），客户端只读
