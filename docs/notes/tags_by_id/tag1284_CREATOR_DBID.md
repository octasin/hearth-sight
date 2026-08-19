# CREATOR_DBID (1284)

## 机制

存储创建本 entity 的卡牌的 database ID。主要用于附魔（enchantment）实体：一个附魔需要知道是哪个 creator 卡牌生成了它，以便正确显示附魔的画像（portrait）。

`CREATOR_DBID` 区别于 `CREATOR`（313）——从名称推断，后者存储的是 creator entity 的运行时 entity ID，而 `CREATOR_DBID` 存储的是 creator 卡牌的 database ID（即 `EntityDef` 的 card DBID）。两者互补：`CREATOR` 指向运行时实体实例，`CREATOR_DBID` 指向卡牌定义。注意：`CREATOR`（313）的具体行为未经本文档验证，详见「未确认汇总」#3。

当 entity 的 `CREATOR_DBID` 值发生变化时，客户端调用 `ResolveEnchantmentPortraitCardID()` 来处理附魔画像的更新。在队友随从查看器（`TeammateMinionViewer`）中构建附魔 banner 时，也通过此 tag 设置附魔的 portrait card ID。

**值的来源**：未确认——客户端代码中未找到 `SetTag(GAME_TAG.CREATOR_DBID, ...)` 调用。但 tag change handler 的存在（`Entity.cs` 行 951）间接证明值由外部（服务端）设置——否则不会触发 change 事件。推测由服务端在创建附魔 entity 时设置。

**生命周期**：在 entity 创建时由服务端设置，后续不变。随 entity 整个生命周期存续。

## 代码引用

### EntityBase.cs — `GetCreatorDBID()`（行：906-909）

```csharp
public int GetCreatorDBID()
{
    return this.GetTag(GAME_TAG.CREATOR_DBID);
}
```

简单的 getter 封装，通过 `GetTag` 读取此 tag 的值。

### Entity.cs — tag change handler（行：951-955）

```csharp
if (tag == GAME_TAG.CREATOR_DBID)
{
    this.ResolveEnchantmentPortraitCardID(change.newValue);
    return;
}
```

在 entity tag 变更处理流程中，当检测到 `CREATOR_DBID` 发生变化时，调用 `ResolveEnchantmentPortraitCardID` 更新附魔的画像显示。这个变更由服务端同步的 tag change 事件触发。

### Entity.cs — `ResolveEnchantmentPortraitCardID()`（行：1323-1357）

```csharp
private void ResolveEnchantmentPortraitCardID(int creatorDBID)
{
    this.m_enchantmentCreatorCardIDForPortrait = null;
    if (!this.IsEnchantment())
    {
        return;
    }
    if (creatorDBID == 0)
    {
        return;
    }
    DefLoader defLoader = DefLoader.Get();
    EntityDef entityDef = (defLoader != null) ? defLoader.GetEntityDef(creatorDBID, true) : null;
    if (entityDef == null)
    {
        return;
    }
    this.m_enchantmentCreatorCardIDForPortrait = entityDef.GetCardId();
    global::Entity creator = this.GetCreator();
    while (!this.HasEnchantmentPortrait(this.m_enchantmentCreatorCardIDForPortrait))
    {
        if (creator == null || (!creator.IsEnchantment() && creator.GetCardType() != TAG_CARDTYPE.INVALID))
        {
            this.m_enchantmentCreatorCardIDForPortrait = null;
            return;
        }
        entityDef = creator.GetCreatorDef();
        creator = creator.GetCreator();
        if (entityDef == null)
        {
            this.m_enchantmentCreatorCardIDForPortrait = null;
            return;
        }
        this.m_enchantmentCreatorCardIDForPortrait = entityDef.GetCardId();
    }
    // ... (further GameState checks omitted)
}
```

该方法仅在 entity 是附魔（`IsEnchantment()`）且 creatorDBID 非零时执行。它通过 `DefLoader` 查找 creator 卡牌定义，获取其 card ID，然后沿 creator 链向上遍历直到找到拥有附魔画像（`HasEnchantmentPortrait`）的卡牌。如果 creator 链中没有卡牌提供附魔画像，结果置为 null。

### TeammateMinionViewer.cs — `BuildMinionEnchantmentBanner()`（行：114）

```csharp
entity2.SetEnchantmentPortraitCardID(entity2.GetTag(GAME_TAG.CREATOR_DBID));
```

在构建队友随从的附魔 banner 时，用此 tag 的值设置附魔的 portrait card ID，确保附魔显示正确的来源卡牌画像。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATOR | 313 | 存储 creator entity 的运行时 ID，与 CREATOR_DBID（卡牌 database ID）互补 |
| DISPLAYED_CREATOR | 385 | 相邻的 tag change 处理分支，设置显示的 creator 名称 |

## 值语义

**类型**：数值（database ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无 creator，或 creator 卡牌 ID 未设置 |
| >0 | 创建本 entity 的卡牌的 database ID（对应 `EntityDef` 的 card DBID） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 值由服务端在何处设置 | 客户端代码中未找到 SetTag 调用 | 服务端在创建附魔 entity 时设置 |
| 2 | 是否有卡牌静态数据携带此 tag | CARD_TAG.json 中 0 条记录；此 tag 可能仅在运行时设置在附魔 entity 上 | 无 |
| 3 | 与 CREATOR (313) tag 的精确关系——两者总是同时设置还是可以独立存在 | 客户端代码中两者独立读取，无联合约束 | 服务端逻辑 |
