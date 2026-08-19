# ATTACHED (40)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> depth: standard

## 机制

标记一个实体被"附着"到另一个实体上——典型场景是随从被 buff/enchantment 附着。这个 tag 在 EntityBase 中提供了便捷方法 `IsAttached()` 和 `GetAttached()`，供各系统判断实体是否为"附着体"（enchantment/attachment）而非独立实体。

Entity.cs 的 tag 变更处理中，ATTACHED 被显式跳过——意味着 ATTACHED 的变化不需要触发默认的 UI 刷新逻辑，由各自子系统独立处理。

值的来源由服务端在 buff/enchantment 创建时写入。dbf 无静态记录——纯运行时 tag。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：591）
```csharp
ATTACHED = 40,
```

### EntityBase.cs — `IsAttached()`（行：580-583）

```csharp
public bool IsAttached()
{
    return this.HasTag(GAME_TAG.ATTACHED);
}
```

判断实体是否为附着体。使用 `HasTag` 查询，表明 ATTACHED 是布尔语义。

### EntityBase.cs — `GetAttached()`（行：822-825）

```csharp
public int GetAttached()
{
    return this.GetTag(GAME_TAG.ATTACHED);
}
```

返回 ATTACHED tag 的值。虽使用 `GetTag` 返回 int，但从 `IsAttached()` 推断实际为布尔语义（0/1）。

### Entity.cs — `HandleTagChange()`（行：793-801）

```csharp
private void HandleTagChange(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED)
    {
        if (tag <= GAME_TAG.HERO_POWER)
        {
            if (tag <= GAME_TAG.CONTROLLER)
            {
                if (tag != GAME_TAG.ATTACHED)
                {
                    if (tag != GAME_TAG.ZONE)
                    {
                        if (tag != GAME_TAG.CONTROLLER)
                        {
                            return;
                        }
```

ATTACHED 的 tag 变更被跳过——不触发 `HandleTagChange` 中的默认处理逻辑。意味着 ATTACHED 变化不需要通用的 Entity UI 刷新。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZONE | 49 | `HandleTagChange` 中 ATTACHED 与 ZONE 并列——两者都被跳过通用 tag 变更处理，由各自子系统管理 |

## 值语义

**类型**：布尔（从 `IsAttached()` 使用 HasTag 推断）

| 值 | 含义 |
|----|------|
| 0 | 非附着体（独立实体） |
| 1 | 附着体（enchantment/attachment） |

## dbf 数据

dbf 无记录——纯运行时 tag，由服务端在 enchantment 创建时写入。
