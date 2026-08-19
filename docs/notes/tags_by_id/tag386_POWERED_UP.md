# POWERED_UP (386)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 3 files, 7 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅 enum_only 引用

## 机制

POWERED_UP 是一个实时状态 tag，标记实体当前是否处于"充能"（Powered Up）状态。从名称推断，"充能"指实体在满足特定条件后进入的增强状态——影响卡牌显示的文本（AlternateCardTextBuilder 监听此变化）且属于需要回滚的游戏状态（RewindGameSpellController 将其与潜行、法术力量等状态 tag 并列）。从代码中可见，此 tag 在三个不同子系统中被引用：

1. **Entity.cs OnTagChanged** — 值变化时调用 `SetRealTimePoweredUp(change.Value)` 更新实体实时状态
2. **Entity.cs InitRealTimeValues** — 实体初始化时从 tag 列表批量同步实时值
3. **AlternateCardTextWitheScriptDataCardTextBuilder.cs** — 检查 POWERED_UP 状态决定是否使用替代卡牌文本
4. **RewindGameSpellController.cs** — 将 POWERED_UP 列入需要回滚的 tag 列表中

dbf 无记录——此 tag 为纯运行时 tag，值由对局中的 power 脚本动态设置。写入方未在客户端代码中（客户端仅读取并响应变化）。

### 值的来源

推测由服务端 power 脚本在对局中动态设置（例如满足特定条件后激活"充能"效果）。

### 生命周期

在以下时机被读取和处理：
- **实时值初始化**（InitRealTimeValues）：实体创建时批量加载 tag 列表，调用 SetRealTimePoweredUp
- **tag 变化响应**（OnTagChanged）：对局中值变化时，调用 SetRealTimePoweredUp 更新状态并触发 UI 刷新
- **卡牌文本构建**（OnTagChange in AlternateCardTextBuilder）：值变化时可能触发卡牌描述文本的更新
- **法术回滚**（RewindGameSpellController）：作为需要回滚的 tag 之一参与回滚逻辑

## 代码引用

### Entity.cs — OnTagChanged 充能状态更新（行：239-251）

```csharp
else if (tag <= GAME_TAG.POWERED_UP)
{
    if (tag == GAME_TAG.IMMUNE_WHILE_ATTACKING)
    {
        this.SetRealTimeIsImmuneWhileAttacking(change.Value);
        return;
    }
    if (tag != GAME_TAG.POWERED_UP)
    {
        return;
    }
    this.SetRealTimePoweredUp(change.Value);
    return;
}
```

在 OnTagChanged 的分支判别中，POWERED_UP 与 IMMUNE_WHILE_ATTACKING 在同一 tag 范围内。匹配到 POWERED_UP 时调用 SetRealTimePoweredUp 更新实体实时状态。

### Entity.cs — InitRealTimeValues 批量初始化（行：2828, 2913）

```csharp
// 第一处 (line 2828)
if (name <= GAME_TAG.POWERED_UP)
{
    // ... 匹配 PREMIUM, DIVINE_SHIELD 等前置 tag ...

// 第二处 (line 2913)
if (name != GAME_TAG.POWERED_UP)
{
    continue;
}
this.SetRealTimePoweredUp(tag.Value);
continue;
```

在 InitRealTimeValues 方法中，遍历实体初始 tag 列表。POWERED_UP 出现两次——第一次作为范围判别（line 2828），第二次（line 2913）实际调用 SetRealTimePoweredUp 设置初始状态。

### AlternateCardTextWitheScriptDataCardTextBuilder.cs — OnTagChange 文本触发（行：100-108）

```csharp
public override void OnTagChange(Card card, TagDelta tagChange)
{
    GAME_TAG tag = (GAME_TAG)tagChange.tag;
    if (tag <= GAME_TAG.POWERED_UP)
    {
        if (tag - GAME_TAG.TAG_SCRIPT_DATA_NUM_1 > 1 && tag != GAME_TAG.POWERED_UP)
        {
            goto IL_5C;
        }
    }
```

在替代卡牌文本构建器中，POWERED_UP 的 tag 变化被监听——当此值变化时不会跳转到 IL_5C（跳过处理），意味着会触发卡牌描述的重新构建（显示不同的卡牌文本）。

### RewindGameSpellController.cs — 回滚 tag 列表（行：210-220）

```csharp
GAME_TAG.STEALTH,
GAME_TAG.CURRENT_SPELLPOWER_BASE,
GAME_TAG.SPELLPOWER_ARCANE,
// ... 其他法术力量 tag ...
GAME_TAG.SPELLPOWER_PHYSICAL,
GAME_TAG.POWERED_UP
};
```

POWERED_UP 被列入 RewindGameSpellController 的 tag 列表中——与其他需要在法术回滚时被重置的 tag（潜行、法术力量各流派）并列。说明此 tag 在法术效果被回滚/重新计算时需要参与状态恢复。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMUNE_WHILE_ATTACKING | — | Entity.cs OnTagChanged 中与 POWERED_UP 共享同一 tag 范围分支 |
| ELEMENTAL_POWERED_UP | 532 | 命名模式相似（*_POWERED_UP），推测关联元素种族的充能变体 |
| TAG_SCRIPT_DATA_NUM_1 | — | AlternateCardTextBuilder 中与 POWERED_UP 共享 OnTagChange 监听 |
| SPELLPOWER_* 系列 | — | RewindGameSpellController 中与 POWERED_UP 同列表，共享回滚逻辑 |

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 非零 | 实体处于"充能"状态（如满足了触发条件） |

客户端代码中仅读取和响应变化，不写入。具体值的含义（0 vs 1 或更多值）需从服务端逻辑确认。

## dbf 数据

dbf 无记录——纯运行时 tag，值由服务端 power 脚本动态设置。
