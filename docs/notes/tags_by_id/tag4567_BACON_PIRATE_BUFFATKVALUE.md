# BACON_PIRATE_BUFFATKVALUE (4567)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅有 enum_only 引用

## 机制

BACON_PIRATE_BUFFATKVALUE 是酒馆战棋海盗种族（Pirate）buff tooltip 的攻击力数据源 tag。它本身不驱动 UI 渲染——而是作为 Player 实体上的攻击力 buff 值存储器，被 tooltip 渲染流程间接读取。

在 `TooltipPanelManager.GetTagsForBuffTooltip()` 中，当 tooltip tag 为 `BACON_PIRATE_TOOLTIP` 时，系统将攻击力 tag 映射到此 tag（`BACON_PIRATE_BUFFATKVALUE`），将生命值 tag 映射到 `BACON_PIRATE_BUFFHEALTHVALUE`。随后 `SetupKeywordPanelIfNecessary()` 从 Player 实体读取这两个 tag 的值，格式化为 "+X/+Y" 显示在 tooltip 中。

写入方未在客户端代码中——tag 值由服务端控制，在 tooltip 渲染时从 Player 实体读取。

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

作为海盗 buff tooltip 的攻击力数据源 tag 被引用。与该分支中元素（ELEMENTAL）和酒馆法术（TAVERN_SPELL）的对应 tag 功能相同。

### GAME_TAG.cs — 枚举定义（行：361）
```csharp
BACON_PIRATE_BUFFATKVALUE = 4567,
```

## 值语义

从代码推断：整数型 buff 计数值。tooltip 渲染时通过 `player2.GetTag(enumTag)` 读取，与对应的生命值 tag 一起格式化为 "+X/+Y" 显示。tag 值由服务端维护，客户端只读。

## dbf 数据

无 dbf 记录——纯运行时 tag，不在任何卡牌上静态配置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PIRATE_BUFFHEALTHVALUE | 4568 | 同一 GetTagsForBuffTooltip 分支的生命值数据源 tag |
| BACON_PIRATE_TOOLTIP | 4613 | 触发此 tag 被映射的 UI tooltip tag |
| BACON_ELEMENTAL_BUFFATKVALUE | 4002 | 元素种族的对应攻击力 buff tag（相同功能、不同种族） |
| TAVERN_SPELL_ATTACK_INCREASE | 3989 | 酒馆法术的对应攻击力 buff tag |
