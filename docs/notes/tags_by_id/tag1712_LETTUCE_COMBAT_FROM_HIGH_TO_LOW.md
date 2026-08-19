# LETTUCE_COMBAT_FROM_HIGH_TO_LOW (1712)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag）

## 机制

此 tag 控制佣兵战棋模式中，佣兵技能在列表中的**排序方向**。它是一个布尔值 tag，存储在 game entity 上。

在 `LettuceMissionEntity.ShouldSortAbilitiesLowToHigh()` 中，如果 game entity **没有**此 tag，则技能按"低到高"排序（`result = true`）；如果**有**此 tag，则技能按"高到低"排序（`result = false`）。方法的命名（`ShouldSortAbilitiesLowToHigh`）和默认返回值（`true`）表明"低到高"是默认行为，此 tag 的存在则反转排序方向。

从名称推断，"HIGH_TO_LOW"意味着佣兵技能按某数值降序排列——"战斗从高到低"。排序所依据的键（如攻击力、速度值）以及调用 `ShouldSortAbilitiesLowToHigh()` 的上下文在客户端代码中未直接展示在此方法内。

值的来源：dbf 无记录——纯运行时 tag，存储在 game entity 上。推测由服务端在佣兵对局的特定关卡或规则下设置。index 仅 HasTag 引用，客户端只读。

## 代码引用

### LettuceMissionEntity.cs — `ShouldSortAbilitiesLowToHigh()`（行：1178）

```csharp
protected bool ShouldSortAbilitiesLowToHigh()
{
    bool result = true;
    GameState gameState = GameState.Get();
    GameEntity gameEntity = (gameState != null) ? gameState.GetGameEntity() : null;
    if (gameEntity != null)
    {
        result = !gameEntity.HasTag(GAME_TAG.LETTUCE_COMBAT_FROM_HIGH_TO_LOW);
    }
    return result;
}
```

HasTag 检查反转排序方向：有此 tag → `ShouldSortAbilitiesLowToHigh` 返回 false（即高到低）；无此 tag → 返回 true（低到高，默认）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| 无明确关联 tag | — | 此 tag 在 `ShouldSortAbilitiesLowToHigh()` 中独立判断，未与其他 tag 联动 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 技能按低到高排序（默认） |
| 1（有此 tag） | 技能按高到低排序 |

dbf 无记录。此 tag 为纯运行时标记。
