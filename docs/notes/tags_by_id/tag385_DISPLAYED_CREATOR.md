# DISPLAYED_CREATOR (385)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅 enum_only 引用

## 机制

DISPLAYED_CREATOR 是一个纯运行时 tag，用于在客户端显示"创造者"信息。当实体是由其他卡牌生成的（如发现、随机生成），此 tag 记录生成该实体的源卡牌或源玩家的实体 ID。

代码中有两处 enum_only 引用：
1. **Entity.cs** — OnTagChanged 中检测到此 tag 变化时，调用 `SetDisplayedCreatorName(change.newValue)` 更新 UI 显示的创造者名称
2. **PowerTaskList.cs** — 在 power 任务列表处理中，检查实体 tag 变化是否为 DISPLAYED_CREATOR，且值是否在特定列表中，用于判断是否需要记录到历史管理器

dbf 无记录——此 tag 的值完全由服务端在运行时动态设置，不在任何静态数据表中。

### 值的来源

运行时由服务端写入。从代码可见，Entity.cs 仅响应 tag 变化并更新 UI 显示——不主动写入此 tag。

### 生命周期

服务端在实体创建时写入创造者实体 ID。客户端通过 OnTagChanged 监听变化，触发 UI 更新。对局中值推测不会变化（创造者固定）。

## 代码引用

### Entity.cs — OnTagChanged 创造者名称更新（行：946-949）

```csharp
if (tag == GAME_TAG.DISPLAYED_CREATOR)
{
    this.SetDisplayedCreatorName(change.newValue);
    return;
}
if (tag == GAME_TAG.CREATOR_DBID)
{
    this.ResolveEnchantmentPortraitCardID(change.newValue);
    return;
}
```

当 DISPLAYED_CREATOR 值变化时，调用 SetDisplayedCreatorName 更新卡牌上显示的创造者名称。相邻代码处理 CREATOR_DBID 时解析附魔来源卡牌的画像 ID。

### PowerTaskList.cs — power 任务历史判断（行：1474-1477）

```csharp
else if (name == GAME_TAG.DISPLAYED_CREATOR && list != null && list.Contains(tag2.Value))
{
    flag10 = true;
}
```

在代码中用于判断是否需要将此次 tag 变化记录到历史管理器中——当 DISPLAYED_CREATOR 变化且新值在 `list`（一个外部传入的实体 ID 集合，其来源未在此代码段展开）中时，标记需要记录历史。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATOR_DBID | 1284 | Entity.cs OnTagChanged 中与 DISPLAYED_CREATOR 相邻处理，用于解析附魔来源的卡牌画像 ID |
| HERO_POWER_ENTITY | 1646 | 英雄技能实体 ID tag；Entity.cs OnTagChanged 中 DISPLAYED_CREATOR 所在分支的上层标签（`tag <= GAME_TAG.HERO_POWER_ENTITY`） |

## 值语义

**类型**：引用（实体 ID）

| 值 | 含义 |
|----|------|
| 实体 ID | 创造此实体的源实体 ID（如生成此卡牌的卡牌、英雄技能所属的英雄实体等） |

写入方未在客户端代码中。从 SetDisplayedCreatorName 的使用推断，值为创造者实体的 ID，用于查找创造者名称并显示在卡牌 UI 上。

## dbf 数据

dbf 无记录——纯运行时 tag，值由服务端动态设置。
