# BACON_PIRATE_BUFFHEALTHVALUE (4568)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅有 enum_only 引用

## 机制

BACON_PIRATE_BUFFHEALTHVALUE 是酒馆战棋海盗种族（Pirate）buff tooltip 的生命值数据源 tag，与 `BACON_PIRATE_BUFFATKVALUE` (4567) 成对使用。它本身不驱动 UI 渲染——而是作为 Player 实体上的生命值 buff 值存储器。

在 `TooltipPanelManager.GetTagsForBuffTooltip()` 中，当 tooltip tag 为 `BACON_PIRATE_TOOLTIP` (4613) 时，此 tag 被映射为生命值数据源。随后 `SetupKeywordPanelIfNecessary()` 从 Player 实体读取攻击力和生命值两个 tag，格式化为 "+X/+Y" 显示在 tooltip 中。

写入方未在客户端代码中——tag 值由服务端控制。

## 代码引用

### TooltipPanelManager.cs — GetTagsForBuffTooltip()（行：1491-1496）

```csharp
if (tagTooltip == GAME_TAG.BACON_PIRATE_TOOLTIP)
{
    atkTag = GAME_TAG.BACON_PIRATE_BUFFATKVALUE;
    healthTag = GAME_TAG.BACON_PIRATE_BUFFHEALTHVALUE;
    return;
}
```

作为海盗 buff tooltip 的生命值数据源 tag。与同分支中 `BACON_PIRATE_BUFFATKVALUE` 成对映射。

### GAME_TAG.cs — 枚举定义（行：363）
```csharp
BACON_PIRATE_BUFFHEALTHVALUE,
```

## 值语义

从代码推断：整数型 buff 计数值。tooltip 渲染时通过 `player2.GetTag(enumTag2)` 读取，与攻击力 tag 一起格式化为 "+X/+Y" 显示。tag 值由服务端维护，客户端只读。

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PIRATE_BUFFATKVALUE | 4567 | 同一 GetTagsForBuffTooltip 分支的攻击力数据源 tag |
| BACON_PIRATE_TOOLTIP | 4613 | 触发此 tag 被映射的 UI tooltip tag |
| BACON_ELEMENTAL_BUFFHEALTHVALUE | 4001 | 元素种族的对应生命值 buff tag（相同功能、不同种族） |
| TAVERN_SPELL_HEALTH_INCREASE | 3990 | 酒馆法术的对应生命值 buff tag |
