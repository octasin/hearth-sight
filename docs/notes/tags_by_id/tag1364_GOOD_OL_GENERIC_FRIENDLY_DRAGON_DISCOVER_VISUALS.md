> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS (1364)

## 机制

这是一个视觉标记 tag，用于指定"发现"（Discover）类卡牌使用龙族主题的视觉效果。从名称推断，它是为"好老通用友善龙族发现"（Good Ol' Generic Friendly Dragon Discover）定制的外观方案。

客户端代码中，`ChoiceCardMgr` 在两处使用此 tag：

1. **tag 检查映射**：在初始化阶段，根据卡牌实体上的 tag 判断使用哪种发现视觉效果——如果实体有此 tag，则映射到龙族发现视觉效果（`m_DragonChoiceEffectData`）。
2. **效果获取**：在获取发现效果数据时，检查来源卡牌是否设置了此 tag，如果是则返回龙族效果数据。

与同一代码路径中的其他 tag（USE_DISCOVER_VISUALS、BACON_IS_MAGIC_ITEM_DISCOVER）并列，构成多套发现视觉方案的 switch。

### 值的来源

值的来源和写入方未在客户端代码中——客户端仅读取（HasTag）。推测此 tag 的值由服务端在卡牌定义中设置，或运行时由 power 脚本写入。dbf 中无此 tag 的记录。

### 生命周期

推测在卡牌实体创建时设置，对局期间不变。客户端未发现 SetTag 写入调用，写入方由服务端或 power 脚本控制。

## 代码引用

### ChoiceCardMgr.cs — tag 映射初始化（行：43）
```csharp
else if (tag != GAME_TAG.USE_DISCOVER_VISUALS)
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
```
在 tag 特定选择效果（TagSpecificChoiceEffect）的初始化中，遍历实体上的 tag 并匹配到对应的视觉效果数据。GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS 在此处的具体逻辑在嵌套的 else-if 链外部，推测映射到龙族效果数据。

### ChoiceCardMgr.cs — 效果数据获取（行：1653）
```csharp
if (sourceCard.GetEntity().HasTag(GAME_TAG.GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS))
{
    return this.m_DragonChoiceEffectData;
}
```
在获取发现效果数据时，如果来源卡牌有此 tag，直接返回龙族发现效果数据。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| USE_DISCOVER_VISUALS | 1135 | 同为发现视觉效果选择，在同类嵌套 if-else 链中并列判断 |
| BACON_IS_MAGIC_ITEM_DISCOVER | 2571 | 同为发现视觉效果选择，酒馆魔法物品发现专用 |

## 值语义

**类型**：布尔（从名称和使用方式推断）

| 值 | 含义 |
|----|------|
| 0 | 不使用龙族发现视觉 |
| 1 | 使用龙族发现视觉（Good Ol' Generic Friendly Dragon 主题） |

值语义基于代码行为推断——代码仅做 HasTag 检查（存在性检查），因此 tag 表现为布尔语义。
