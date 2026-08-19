# USE_DISCOVER_VISUALS (1342)

## 机制

此 tag 标记一张卡牌应使用"发现"UI（三选一界面）展示选择效果，即使该卡牌本身并不使用 DISCOVER (415) 关键字机制。

客户端 ChoiceCardMgr 在构建选择界面数据时检查此 tag：若来源卡牌携带此 tag，则直接使用预设的 Discover 选择效果数据（`m_DiscoverChoiceEffectData`），使卡牌呈现出与 Discover 卡牌相同的三选一视觉表现。这是一种视觉复用机制——让非 Discover 效果也能展示标准的 Discover 选择界面，而无需为每个效果单独配置 UI。

### 值的来源

来自 dbf 静态表（CARD_TAG），记录在卡牌定义中。CARD_TAG 共 634 条记录，全部值为 1，其中 3 条为 reference tag。此 tag 在客户端仅被读取，不被写入。

### 生命周期

卡牌加载时从 dbf 读取，对局中不变。客户端在需要展示该卡牌触发的选择界面时读取此 tag 决定 UI 样式。

## 代码引用

### ChoiceCardMgr.cs — `ChoiceCardMgr()` 构造函数（行：24-61）
```csharp
foreach (ChoiceCardMgr.TagSpecificChoiceEffect tagSpecificChoiceEffect in this.m_TagSpecificChoiceEffectData)
{
    GAME_TAG tag = tagSpecificChoiceEffect.m_Tag;
    if (tag != GAME_TAG.ADAPT)
    {
        if (tag != GAME_TAG.USE_DISCOVER_VISUALS)
        {
            if (tag != GAME_TAG.GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS)
            {
                if (tag == GAME_TAG.BACON_IS_MAGIC_ITEM_DISCOVER)
                {
                    if (tagSpecificChoiceEffect.m_ValueSpellMap.Count > 0)
                    {
                        this.m_TrinketChoiceEffectData = tagSpecificChoiceEffect.m_ValueSpellMap[0].m_ChoiceEffectData;
                    }
                }
            }
            else if (tagSpecificChoiceEffect.m_ValueSpellMap.Count > 0)
            {
                this.m_DragonChoiceEffectData = tagSpecificChoiceEffect.m_ValueSpellMap[0].m_ChoiceEffectData;
            }
        }
        else if (tagSpecificChoiceEffect.m_ValueSpellMap.Count > 0)
        {
            this.m_DiscoverChoiceEffectData = tagSpecificChoiceEffect.m_ValueSpellMap[0].m_ChoiceEffectData;
        }
    }
    // ... ADAPT 和 GEARS 分支
}
```
构造函数遍历 tag 专属选择效果配置，将 USE_DISCOVER_VISUALS 对应的选择效果数据存入 `m_DiscoverChoiceEffectData` 字段备用。

### ChoiceCardMgr.cs — `GetChoiceEffectDataForCard()`（行：1615-1662）
```csharp
private ChoiceCardMgr.ChoiceEffectData GetChoiceEffectDataForCard(Card sourceCard)
{
    if (sourceCard == null)
    {
        return null;
    }
    // ... 先检查卡牌专属效果、tag 专属+值匹配效果 ...
    if (sourceCard.GetEntity().HasTag(GAME_TAG.USE_DISCOVER_VISUALS))
    {
        return this.m_DiscoverChoiceEffectData;
    }
    if (sourceCard.GetEntity().HasReferencedTag(GAME_TAG.ADAPT))
    {
        return this.m_AdaptChoiceEffectData;
    }
    // ... 继续检查 GEARS / DRAGON_DISCOVER / TRINKET ...
    return null;
}
```
当来源卡牌 `HasTag(USE_DISCOVER_VISUALS)` 时，直接返回预设的 Discover 选择效果数据，使该卡牌触发选择时呈现 Discover 风格的三选一界面。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DISCOVER | 415 | 视觉复用目标——USE_DISCOVER_VISUALS 让非 Discover 卡牌使用相同的选择 UI |
| ADAPT | 795 | 同类 tag——各自控制对应选择效果的 UI 样式 |
| GEARS | 1286 | 同类 tag——控制齿轮选择 UI |
| GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS | 1172 | 同类 tag——控制龙类 Discover UI |
| BACON_IS_MAGIC_ITEM_DISCOVER | 1352 | 同类 tag——控制战棋饰品 Discover UI |
| BACON_DISCOVER_TOOLTIP_ENABLED | 1655 | 同类 tag——控制战棋 Discover 提示 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不使用 Discover 视觉特效（或未设置） |
| 1 | 使用 Discover 三选一 UI 展示该卡牌的选择效果 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | CARD_TAG 中仅值 1 出现，值 0 是否存在 | dbf 中此 tag 仅显式设为 1 的记录，0 可能是默认值 | GAME_TAG 枚举定义中此 tag 存在，但 CARD_TAG 查询无值为 0 的记录 |
