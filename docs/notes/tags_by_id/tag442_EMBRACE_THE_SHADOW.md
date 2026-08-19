# EMBRACE_THE_SHADOW (442)

> **数据状态**：`_query_tag_index.py` → 客户端有 GAME_TAG 枚举引用但无 HasTag/GetTag/SetTag 消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 与牧师法术牌"暗影之拥"（Embrace the Shadow）有关——该卡牌效果为"在本回合中，你的治疗转而造成伤害"。

客户端 C# 代码显示：当此 tag 发生变化时，Player 的 `OnTagChanged` 处理器会在英雄卡牌上切换 `SpellType.EMBRACE_THE_SHADOW` 视觉特效。这与 `LOCK_AND_LOAD` (414) 的模式完全一致——都是纯视觉标记 tag，服务端在效果激活时设置 tag，客户端响应变化以显示/隐藏英雄卡牌上的对应视觉特效。

值的写入由服务端控制（效果激活时设置，回合结束时清除）。客户端只响应 tag 变化来切换视觉效果，不直接参与游戏逻辑。

## 代码引用

### Player.cs — OnTagChanged 处理器（行：1217-1223）
```csharp
if (tag != GAME_TAG.EMBRACE_THE_SHADOW)
{
    return;
}
Card heroCard2 = this.GetHeroCard();
this.ToggleActorSpellOnCard(heroCard2, change, SpellType.EMBRACE_THE_SHADOW);
return;
```
当 `EMBRACE_THE_SHADOW` tag 发生变化时，客户端获取英雄卡牌对象，切换 `SpellType.EMBRACE_THE_SHADOW` 视觉特效。此代码在 Player 的 OnTagChanged 大分支中，与 `LOCK_AND_LOAD` (414) 的逻辑相邻且模式一致。

### GAME_TAG.cs — 枚举定义（行：1277）
```csharp
EMBRACE_THE_SHADOW = 442,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOCK_AND_LOAD | 414 | 同一 OnTagChanged 分支中的相邻 tag，同为英雄卡牌视觉特效标记，模式一致（ToggleActorSpellOnCard） |

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 1 | 效果激活，显示英雄卡牌视觉特效 |
| 0 | 效果未激活，隐藏特效 |
