# TITAN_ABILITY_USED_2 (3141)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

TITAN_ABILITY_USED_2 标记泰坦（Titan）随从的第二个技能是否已被使用。与 TITAN_ABILITY_USED_1 和 TITAN_ABILITY_USED_3 共同管理泰坦的三个独立技能使用状态。

消费代码与 1/3 共享相同的三个文件位置：

- **Entity.cs**（行 439-440、2995-2996）：tag 变更时调用 `SetRealTimeTitanAbilityUsed2(change.Value)`
- **Actor.cs**（行 5598-5601）：非零值时发送 `DeactivateCenterPip` 事件（禁用中间技能点）
- **TagVisualConfiguration.cs**（行 650）：与其他两个 tag 一起参与 `HAS_USABLE_TITAN_ABILITY` 条件判断

dbf 中无记录——服务端动态写入。GAME_TAG.cs 中紧接 `TITAN_ABILITY_USED_1 = 3140` 之后，无显式赋值，自动递增为 3141。

### 值的来源

推测由服务端 power 脚本在玩家激活泰坦技能 2 时写入。

### 生命周期

泰坦技能 2 被使用时由服务端写入。写入方未在客户端代码中。

## 代码引用

### Entity.cs — tag change handler（行：439-440）

```csharp
case GAME_TAG.TITAN_ABILITY_USED_2:
    this.SetRealTimeTitanAbilityUsed2(change.Value);
    return;
```

### Actor.cs — 视觉效果（行：5598-5601）

```csharp
if (tagChanged == GAME_TAG.TITAN_ABILITY_USED_2)
{
    component.SendEvent("DeactivateCenterPip");
    return;
}
```

### TagVisualConfiguration.cs — 可用性判断（行：650）

```csharp
if (entity3 != null && entity3.IsTitan() && (!entity3.HasTag(GAME_TAG.TITAN_ABILITY_USED_1) || !entity3.HasTag(GAME_TAG.TITAN_ABILITY_USED_2) || !entity3.HasTag(GAME_TAG.TITAN_ABILITY_USED_3)))
{
    flag = true;
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TITAN_ABILITY_USED_1 | 3140 | 同一系统——标记技能 1 使用状态 |
| TITAN_ABILITY_USED_3 | 3142 | 同一系统——标记技能 3 使用状态 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 泰坦技能 2 已被使用——中间 pip 禁用 |
| 0 | 泰坦技能 2 尚未使用——仍可选择 |
