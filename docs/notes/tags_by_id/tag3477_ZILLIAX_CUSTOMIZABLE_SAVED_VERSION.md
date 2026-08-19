# ZILLIAX_CUSTOMIZABLE_SAVED_VERSION (3477)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记一个实体是"已保存的 Zilliax 自定义版本"——即玩家确认并保存的 Zilliax 组合结果。Zilliax 自定义系统允许玩家选择功能模块 + 外观模块组合。组合过程中的中间实体（预览实体）不携带此 tag；只有当玩家确认并保存后，最终实体才被标记为 `ZILLIAX_CUSTOMIZABLE_SAVED_VERSION = 1`。

客户端消费在三个位置：

1. **`GameUtils.IsZilliaxCard()`**（行 3713）：判定一个实体是否为 Zilliax 卡牌时，检查三个条件：有 COSMETICMODULE、有 FUNCTIONALMODULE、或有 SAVED_VERSION。任一成立即为 Zilliax 卡牌。

2. **`GameUtils.IsSavedZilliaxVersion()`**（行 3725）：专门检查实体是否为"已保存版本"——仅检查 SAVED_VERSION tag。这是区分"正在编辑中"和"已确认保存"的关键判断。

3. **`ZilliaxDeckSideboardTray`**（行 264）：在构建预览实体时，将 SAVED_VERSION 设为 1——预览实体也需要标记为"已保存版本"以通过 `IsZilliaxCard()` 和 `IsSavedZilliaxVersion()` 的检查。

### 值的来源

dbf 无记录——纯运行时 tag。由客户端代码动态设置（Zilliax 预览构建时设为 1；推测实际保存流程中也由客户端或服务端设为 1）。

### 生命周期

客户端在 Zilliax 自定义流程中动态设置。保存后持久存在（标记为最终版本），预览构建时临时设为 1。

## 代码引用

### GameUtils.cs — `IsZilliaxCard()`（行：3711-3714）

```csharp
public static bool IsZilliaxCard(EntityDef entityDef)
{
    return entityDef != null && (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION));
}
```

判断实体是否为 Zilliax 相关卡牌。三个条件 OR 逻辑：是功能模块、是外观模块、或是已保存版本。SAVED_VERSION 作为第三个独立判定条件——允许组合后的最终卡牌不被归为"模块"但仍然被识别为 Zilliax 卡牌。

### GameUtils.cs — `IsSavedZilliaxVersion()`（行：3723-3726）

```csharp
public static bool IsSavedZilliaxVersion(EntityDef entityDef)
{
    return entityDef != null && entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION);
}
```

专门判定实体是否为已保存的 Zilliax 版本。仅检查 SAVED_VERSION 一个条件——用于区分编辑中的模块和已确认的最终组合。

### ZilliaxDeckSideboardTray.cs — 预览构建（行：264）

```csharp
map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION] = 1;
```

在构建 Zilliax 预览实体时，显式将 SAVED_VERSION 设为 1。这确保预览实体能通过 `IsZilliaxCard()` 和 `IsSavedZilliaxVersion()` 的检查，在 UI 中被正确识别和展示。

### GAME_TAG.cs — 枚举定义（行：2131）

```csharp
ZILLIAX_CUSTOMIZABLE_SAVED_VERSION = 3477,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE | 3377 | `IsZilliaxCard()` 中并列的条件之一——功能模块标记 |
| ZILLIAX_CUSTOMIZABLE_COSMETICMODULE | 3376 | `IsZilliaxCard()` 中并列的条件之一——外观模块标记 |
| ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE | 3470 | 同批次预览构建中一起设置的 Zilliax 标签——功能模块-外观关联 |
| ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE | 3450 | 对称的链接 tag——外观模块-功能模块关联 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非已保存版本——模块卡牌或编辑中的中间实体 |
| 1 | 已保存的 Zilliax 自定义版本——通过 `IsZilliaxCard()` 和 `IsSavedZilliaxVersion()` 判定 |

### dbf 记录

无 dbf 记录——纯运行时 tag。由客户端在 Zilliax 预览保存流程中动态设置。
