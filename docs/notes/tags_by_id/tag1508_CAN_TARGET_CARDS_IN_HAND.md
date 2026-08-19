# CAN_TARGET_CARDS_IN_HAND (1508)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 26 records (CARD_TAG) | `_query_card_tag.py` → 26 cards
> 🔵 客户端可验证

## 机制

此 tag 标记一张卡牌（通常是法术或英雄技能）是否可以指向手牌中的卡牌作为目标。客户端在 `Entity.HasHandTarget()` 中读取该 tag：若值 ≤ 0，直接返回 false（无手牌目标能力）；若 > 0，则进一步检查当前网络选项的目标列表中是否包含手牌区（`TAG_ZONE.HAND`）的实体。

该 tag 的写入方未在客户端代码中暴露，推测由 dbf 静态配置（26 张卡牌 dbf 记录值均为 1）或服务端在运行时设置。对局中值是否会变化，客户端代码无法确认。

## 代码引用

### Entity.cs — `HasHandTarget()`（行：3887-3912）

```csharp
public bool HasHandTarget()
{
    if (base.GetTag(GAME_TAG.CAN_TARGET_CARDS_IN_HAND) <= 0)
    {
        return false;
    }
    GameState gameState = GameState.Get();
    Network.Options.Option option = (gameState != null) ? gameState.GetSelectedNetworkOption() : null;
    if (option == null)
    {
        return false;
    }
    new List<int>();
    foreach (Network.Options.Option.TargetOption targetOption in option.Main.Targets)
    {
        if (targetOption.PlayErrorInfo.IsValid())
        {
            global::Entity entity = GameState.Get().GetEntity(targetOption.ID);
            if (entity != null && entity.GetCard() != null && entity.GetCard().GetZone() != null && entity.GetCard().GetZone().m_ServerTag == TAG_ZONE.HAND)
            {
                return true;
            }
        }
    }
    return false;
}
```

三步检查：(1) 实体是否有此 tag 且值 > 0；(2) 是否有有效的网络选项；(3) 选项目标中是否有手牌区的实体。全部满足才返回 true。

### GAME_TAG.cs — 枚举定义（行：521）

```csharp
CAN_TARGET_CARDS_IN_HAND = 1508,
```

## 关联 tag

无明确关联 tag——此 tag 在 `HasHandTarget()` 中独立使用，不与其他 tag 联动。

## 值语义

**类型**：布尔（数值 0/1）。代码使用 `<= 0` 而非 `== 0` 检查，理论上可能支持 >1 的值（如"可指定手牌中的 N 个目标"），但 dbf 中所有 26 条记录值均为 1，客户端未发现 >1 的使用场景。

| 值 | 含义 |
|----|------|
| 0 | 无手牌目标能力 |
| 1 | 可以指向手牌中的卡牌作为目标 |

**dbf**：26 条 CARD_TAG 记录，所有记录值均为 1。分布在不同扩展包的卡牌（如 cardId 67826, 100694 等），均为具有"选择手牌中的卡牌"效果的卡牌。
