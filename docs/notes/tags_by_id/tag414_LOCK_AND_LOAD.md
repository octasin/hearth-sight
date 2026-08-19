# LOCK_AND_LOAD (414)

> **数据状态**：`_query_tag_index.py` → 客户端有 GAME_TAG 枚举引用但无 HasTag/GetTag/SetTag 消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 可能与"装填子弹"（Lock and Load）类效果有关——这是猎人职业的一张法术牌效果："在本回合中，每当你使用一张法术，随机将一张猎人职业牌置入你的手牌"。

客户端 C# 代码显示：当此 tag 发生变化时，Player 的 `OnTagChanged` 处理器会在英雄卡牌上切换一个视觉特效（`SpellType.LOCK_AND_LOAD`）。这表明此 tag 是一个纯视觉标记——当玩家拥有 Lock and Load 效果时，服务端设置此 tag，客户端在英雄卡牌上显示对应特效，提醒玩家该效果处于激活状态。

值的写入由服务端控制（效果激活时设置，效果过期时清除）。客户端只响应 tag 变化来切换视觉效果，不直接参与游戏逻辑。

## 代码引用

### Player.cs — OnTagChanged 处理器（行：1176-1182）
```csharp
if (tag <= GAME_TAG.CHOOSE_BOTH)
{
    if (tag == GAME_TAG.LOCK_AND_LOAD)
    {
        Card heroCard = this.GetHeroCard();
        this.ToggleActorSpellOnCard(heroCard, change, SpellType.LOCK_AND_LOAD);
        return;
    }
    // ...
```
当 `LOCK_AND_LOAD` tag 发生变化时，客户端获取英雄卡牌对象，根据变化值切换 `SpellType.LOCK_AND_LOAD` 视觉特效的开/关状态。此代码在 Player 的 OnTagChanged 大分支中，与 `CHOOSE_BOTH` 等 tag 的逻辑相邻。

### GAME_TAG.cs — 枚举定义（行：1229）
```csharp
LOCK_AND_LOAD = 414,
```

## 关联 tag

无明确关联 tag。`CHOOSE_BOTH` (383) 在 OnTagChanged 代码分支中相邻出现，但仅是代码布局巧合，非游戏逻辑关联。

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 1 | 效果激活，显示英雄卡牌视觉特效 |
| 0 | 效果未激活，隐藏特效 |
