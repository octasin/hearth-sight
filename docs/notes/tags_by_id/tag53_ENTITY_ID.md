# ENTITY_ID (53)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 5 files, 5 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证 — GetTag + SetTag 存在

## 机制

ENTITY_ID 是每个游戏实体的唯一标识符。在炉石的实体系统中，每个 Entity 都拥有一个全局唯一的 ENTITY_ID，用于在游戏状态中定位和引用特定实体。从代码结构推断，`GetEntityId()` 是实体查找的核心方法——作为 EntityBase 的直接属性查询提供。

**读取侧**：EntityBase 提供 `GetEntityId()` 便捷方法（`GetTag(GAME_TAG.ENTITY_ID)`），是实体查找的核心方法——通过 ENTITY_ID 可以在 GameState 中定位到具体实体。

**写入侧**：三个 Teammate 相关组件都会 `SetTag(GAME_TAG.ENTITY_ID)`——TeammateViewer、TeammateMinionViewer 和 TeammateGameModeButtonViewer。这些 UI 组件在创建用于展示队友信息的虚拟实体时，需要手动设置 ENTITY_ID 以匹配服务端数据中的实体 ID，使得客户端能够将 UI 实体与服务端数据关联起来。

此外，Entity.cs 的 `IsNameChange()` 方法中 ENTITY_ID 被列入名称变更检测的 tag 集合——当 ENTITY_ID 变化时，标记为名称变更事件。

### 值的来源

运行时由服务端分配——每个实体创建时获得唯一的 ENTITY_ID。客户端在展示队友数据时通过 SetTag 覆盖此值以匹配服务端 ID。

### 生命周期

- **服务端实体**：创建时分配，全局唯一，对局中不变
- **队友展示实体**：客户端创建虚拟实体时通过 SetTag 设置，关联到服务端队友数据
- 读取频繁——GetEntityId() 是大量实体查找的基础方法

## 代码引用

### EntityBase.cs — `GetEntityId()` 读取（行：959-962）

```csharp
public int GetEntityId()
{
    return this.GetTag(GAME_TAG.ENTITY_ID);
}
```

最基础的读取封装，提供便捷的 GetEntityId() 方法。与 IsSilenced()（读取 SILENCED tag）等方法结构一致，说明这是核心实体属性之一。

### Entity.cs — `IsNameChange()` 名称变更检测（行：1400-1414）

```csharp
private bool IsNameChange(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.CARDTYPE)
    {
        if (tag - GAME_TAG.ZONE > 1 && tag != GAME_TAG.ENTITY_ID && tag != GAME_TAG.CARDTYPE)
        {
            return false;
        }
    }
    else if (tag != GAME_TAG.ZONE_POSITION && tag != GAME_TAG.OVERRIDECARDNAME && tag != GAME_TAG.CARD_NAME_DATA_1)
    {
        return false;
    }
    return true;
}
```

ENTITY_ID 被列入触发名称变更检测的 tag 集合。当 ENTITY_ID 变化时（如队友展示实体被赋予新 ID），`IsNameChange()` 返回 true，触发 UI 名称刷新。

### TeammateGameModeButtonViewer.cs — 按钮实体 ID 设置（行：349）

```csharp
actor.GetEntity().SetTag(GAME_TAG.ENTITY_ID, entityID);
actor.GetEntity().SetTag(GAME_TAG.COST, cost);
```

更新游戏模式按钮对应的实体 ID 和费用，使 UI 能正确关联并显示。

### TeammateMinionViewer.cs — 附魔实体 ID 设置（行：112）

```csharp
entity2 = new global::Entity();
entity2.InitCard();
entity2.ReplaceTags(entityDef.GetTags());
entity2.LoadCard(entityDef.GetCardId(), null, false);
entity2.SetTag(GAME_TAG.ENTITY_ID, enchamentData.EntityID);
entity2.SetTags(enchamentData.Tags);
entity2.SetEnchantmentPortraitCardID(entity2.GetTag(GAME_TAG.CREATOR_DBID));
entity.AddAttachment(entity2);
```

创建队友随从的附魔虚拟实体时，手动设置 ENTITY_ID 为服务端数据中的附魔 EntityID。同时设置附魔的其他 tag、画像 ID 等。

### TeammateViewer.cs — 队友实体 ID 设置（行：367）

```csharp
entity.ReplaceTags(defTags);
entity.SetTag(GAME_TAG.ENTITY_ID, entityData.EntityID);
entity.SetTag<TAG_ZONE>(GAME_TAG.ZONE, zone);
entity.SetTag(GAME_TAG.CONTROLLER, entityData.Friendly ? ... : ...);
entity.SetTag<bool>(GAME_TAG.SUPPRES_ALL_SOUNDS_FOR_ENTITY, true);
entity.SetTag(GAME_TAG.CARDTYPE, entityData.Type);
entity.SetTag(GAME_TAG.TAUNT, 0);
```

为队友实体设置完整 tag 集合时的核心步骤——先替换定义 tag，再逐一覆盖运行时 tag。ENTITY_ID 是第一个被设置的覆盖值，确保实体 ID 与服务端数据一致。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEFINITION | 52 | GAME_TAG.cs 中相邻枚举（52/53），从名称推断可能为实体定义索引 |
| ZONE | — | Entity.cs IsNameChange 中与 ENTITY_ID 共享分支 |
| OVERRIDECARDNAME | — | Entity.cs IsNameChange 中与 ENTITY_ID 同属名称变更检测集合 |
| CREATOR_DBID | 1284 | TeammateMinionViewer 中与 ENTITY_ID 同时设置 |
| PLAYER_ID | 30 | Player 类的 GetPlayerId() 与 GetEntityId() 方法结构对称 |
| COPIED_FROM_ENTITY_ID | 1565 | 命名模式相似（*_ENTITY_ID），推测记录复制来源 |

## 值语义

**类型**：数值（全局唯一标识符）

| 值 | 含义 |
|----|------|
| 整数 | 实体的全局唯一 ID，由服务端在对局中分配 |

客户端既读取也写入（仅在队友展示的虚拟实体场景下写入）。服务端分配的 ID 在创建后不变；客户端 SetTag 场景下根据服务端数据覆盖。

## dbf 数据

dbf 无记录——纯运行时 tag，值由服务端在对局中动态分配。
