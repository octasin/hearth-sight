# NON_KEYWORD_POISONOUS (1944)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 4 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 2 cards

## 机制

非关键词毒药——POISONOUS 关键词的功能等价 tag。拥有此 tag 的随从在造成伤害时会消灭受伤的随从，与 POISONOUS (363) 效果完全相同。区别在于 POISONOUS 是游戏内可见的关键词（卡牌文本会显示"剧毒"），而 NON_KEYWORD_POISONOUS 不显示关键词文本——它仅提供毒药效果，不展示关键词 UI。

`IsPoisonous()` 方法将两个 tag 平等对待：`HasTag(POISONOUS) || HasTag(NON_KEYWORD_POISONOUS)` 为真即视为有毒药能力。这意味着游戏逻辑层不区分两者——任何检查毒药能力的代码都通过这个统一入口，两类 tag 的效果完全等价。

### 值的来源

从 dbf 数据推断：2 张卡牌在 CARD_TAG 中配置了此 tag（均为 `isPowerKeywordTag: 1`），值统一为 1（布尔型）。推测值由服务端 power 脚本设置为 1 表示激活，或由 dbf 静态配置后直接生效。

### 生命周期

从代码模式推断：此 tag 为静态布尔属性——卡牌要么有、要么没有毒药效果。`IsPoisonous()` 返回 bool（非 int），推测毒药效果只判断有无、不叠加计数。tag 值在对局中通常不会改变（写入方未在客户端代码中）。

## 代码引用

### EntityBase.cs — `IsPoisonous()`（行：272-275）

```csharp
public bool IsPoisonous()
{
    return this.HasTag(GAME_TAG.POISONOUS) || this.HasTag(GAME_TAG.NON_KEYWORD_POISONOUS);
}
```

统一的毒药判断入口——POISONOUS 和 NON_KEYWORD_POISONOUS 两种 tag 均被视为有毒药能力。

### Entity.cs — `OnTagChanged()` tag 变更范围检查（行：273）

```csharp
else if (tag <= GAME_TAG.NON_KEYWORD_POISONOUS)
{
    if (tag <= GAME_TAG.DORMANT)
    {
        if (tag <= GAME_TAG.PLAYER_TECH_LEVEL)
        // ...
```

此 tag 在 OnTagChanged 处理链中作为范围边界标记——tag ID 在此范围内的变更触发特定 UI/状态刷新逻辑。

### Entity.cs — `OnTagChanged()` 特殊处理分支（行：352）

```csharp
if (tag != GAME_TAG.NON_KEYWORD_POISONOUS)
{
    return;
}
```

在 OnTagChanged 流程中，NON_KEYWORD_POISONOUS 的变更需要触发额外处理（代码在此分支之后继续执行），而其他 tag 在此分支提前返回。

### Entity.cs — 实时 tag 更新循环（行：2949）

```csharp
if (name != GAME_TAG.NON_KEYWORD_POISONOUS)
{
    if (name != GAME_TAG.TITAN)
    {
        continue;
    }
}
```

在实时 tag 更新循环中，NON_KEYWORD_POISONOUS 与 TITAN 一样被列入需要特殊处理的 tag 集合——循环跳过其他 tag 但继续处理这两个。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| POISONOUS | 363 | 功能完全等价——`IsPoisonous()` 检查两者任一为 true |
| TITAN | - | 同处 Entity.cs 实时更新特殊处理集合中 |
| DORMANT | - | 在 Entity.cs tag 变更范围检查中相邻 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无毒药效果 |
| 1 | 有毒药效果（无关键词显示） |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | cardId=69874 (value=1, isPowerKeywordTag=1), cardId=69961 (value=1, isPowerKeywordTag=1) |

2 张卡牌配置此 tag，均为幂关键词 tag（isPowerKeywordTag=1），值统一为 1。
