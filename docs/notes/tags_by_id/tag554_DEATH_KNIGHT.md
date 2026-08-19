# DEATH_KNIGHT (554)

> **数据状态**：`_query_tag_index.py` → 客户端有 GAME_TAG 枚举引用但无 HasTag/GetTag/SetTag 消费代码 | `_query_dbf_tag.py` → 3 条 CARD_TAG 记录 | `_query_card_tag.py` → 3 条记录

## 机制

从名称推断，此 tag 与死亡骑士（Death Knight）英雄有关——或为死亡骑士职业的英雄卡牌标记。

客户端 C# 代码显示：当此 tag 发生变化时，Player 的 `OnTagChanged` 处理器会在英雄卡牌上切换 `SpellType.DEATH_KNIGHT` 视觉特效。这与 `LOCK_AND_LOAD` (414) 和 `EMBRACE_THE_SHADOW` (442) 的模式完全一致——都是英雄卡牌视觉特效标记 tag。服务端在相应效果激活时设置此 tag，客户端响应变化以显示/隐藏英雄卡牌上的对应视觉特效。

从 CARD_TAG 数据看（3 条记录，全部值为 1，无 isPowerKeywordTag），有 3 张卡牌在设计上带有此标记。

## 代码引用

### Player.cs — OnTagChanged 处理器（行：1228-1232）
```csharp
if (tag == GAME_TAG.DEATH_KNIGHT)
{
    Card heroCard3 = this.GetHeroCard();
    this.ToggleActorSpellOnCard(heroCard3, change, SpellType.DEATH_KNIGHT);
    return;
}
```
当 `DEATH_KNIGHT` tag 变化时，客户端获取英雄卡牌对象，切换 `SpellType.DEATH_KNIGHT` 视觉特效。此模式与 `LOCK_AND_LOAD`、`EMBRACE_THE_SHADOW` 一致。

### GAME_TAG.cs — 枚举定义（行：1239）
```csharp
DEATH_KNIGHT = 554,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOCK_AND_LOAD | 414 | 同一 OnTagChanged 分支，同为英雄卡牌视觉特效标记 |
| EMBRACE_THE_SHADOW | 442 | 同一 OnTagChanged 分支，同为英雄卡牌视觉特效标记 |
| DEATH_KNIGHT_TOURIST | 3599 | 同一死亡骑士体系 |

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 1 | 效果激活，显示英雄卡牌视觉特效 |
| 0 | 效果未激活 |
