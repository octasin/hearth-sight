# DONT_SHOW_IN_HISTORY (2015)

> **Tier 1** 🟡 (部分可见) | `_query_tag_index.py` -> in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` -> 1 record (CARD_TAG) | `_query_card_tag.py` -> 1 card

## 机制

DONT_SHOW_IN_HISTORY 标记一个实体不在对局历史记录（history tile）中显示。在 `PowerTaskList` 处理历史记录时，如果实体有此 tag 且值非零，该实体被跳过不生成历史记录条目。

推测这通常用于隐藏内部机制实体（如隐藏的附魔、临时衍生物等），避免它们污染玩家可见的对局历史面板。

dbf 中有 1 条 CARD_TAG 记录（cardId=111723，值=1），表明有一张卡牌静态携带此 tag。

### 值的来源

1 张卡牌通过 dbf CARD_TAG 静态设置为 1。对局中可能由服务端在创建内部实体时动态设置。

### 生命周期

推测在实体创建时由服务端设置，对局中不变化。客户端仅在 PowerTaskList 历史处理中检查。

## 代码引用

### PowerTaskList.cs — 历史记录过滤（行：1460-1464）

```csharp
foreach (Network.Entity.Tag tag2 in histFullEntity.Entity.Tags)
{
    GAME_TAG name = (GAME_TAG)tag2.Name;
    if (name == GAME_TAG.DONT_SHOW_IN_HISTORY && tag2.Value != 0)
    {
        flag8 = true;
        break;
    }
```

在遍历实体 tag 构建历史记录条目时，遇到 DONT_SHOW_IN_HISTORY 且值非零则设置 `flag8 = true` 并跳出循环。当 `flag8` 为 true 时，跳过 `NotifyEntityAffected` 调用，该实体不会在历史记录中被标记为受影响的实体。

同时检查 CARDTYPE=6（战棋卡牌类型）和特定 ZONE 值作为其他排除条件。

### GAME_TAG.cs — 枚举定义

```csharp
DONT_SHOW_IN_HISTORY = 2015,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId=111723, value=1, isReferenceTag=0 |

仅 1 张卡牌静态携带此 tag。非 isReferenceTag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDTYPE | 202 | 同一代码块中作为另一个排除条件——CARDTYPE=6 的战棋实体也被隐藏 |
| ZONE | 67 | 同一代码块中检查特定 zone 值（ZONE=1 PLAY 或 ZONE=7 REMOVEDFROMGAME）作为排除条件 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常在对局历史中显示 |
| 1 | 不显示在对局历史中 |

代码检查 `tag2.Value != 0` 为布尔语义。dbf 唯一记录值为 1。
