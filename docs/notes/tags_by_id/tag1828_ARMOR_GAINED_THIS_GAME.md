# ARMOR_GAINED_THIS_GAME (1828)

> **Tier 1** 🟡 (部分可见) | `_query_tag_index.py` -> in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

ARMOR_GAINED_THIS_GAME 是一个客户端视觉标记 tag，用于触发护甲相关卡牌的手牌攻击力文本刷新。当该 tag 变化时，客户端调用 `UpdateHandCardPowersText` 更新手牌中卡牌的攻击力/生命值显示。

从代码行为推断，这是一个 UI 刷新触发器——当玩家本局获得的护甲量变化时，触发相关卡牌（如根据护甲量获得攻击力的卡牌）的文字更新。tag 本身不参与游戏逻辑计算。它与 ARMOR tag 的区别推测为：ARMOR 存储当前护甲值（可能实时变化），而 ARMOR_GAINED_THIS_GAME 追踪累计获得量（只增不减），两者服务于不同的卡牌效果判定。写入方未在客户端代码中找到，推测由服务端维护。

## 代码引用

### Player.cs — `OnFriendlyPlayerTagChanged()`（行：1726-1740）

```csharp
if (tag == GAME_TAG.ALL_HEALING_DOUBLE)
{
    this.UpdateHandCardPowersText(false);
    this.UpdateHeroPowerBigCard();
    return;
}
if (tag != GAME_TAG.ARMOR_GAINED_THIS_GAME && tag - GAME_TAG.CURRENT_SPELLPOWER_ARCANE > 7)
{
    return;
}
// falls through to:
IL_3CA:
this.UpdateHandCardPowersText(false);
return;
```

当 tag 为 ARMOR_GAINED_THIS_GAME 时，代码穿透条件判断到达 `UpdateHandCardPowersText(false)`，触发手牌攻击力文本刷新。

### GAME_TAG.cs — 枚举定义（行：333 附近）

```csharp
NUM_SPELLS_PLAYED_THIS_GAME = 1780,
```

注：ARMOR_GAINED_THIS_GAME 枚举与 NUM_SPELLS_PLAYED_THIS_GAME 在同一区域。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ALL_HEALING_DOUBLE | 763 | 同一代码块中相邻处理——也触发手牌文本刷新 |
| CURRENT_SPELLPOWER_ARCANE | 3187 | 同一条件判断中的相邻 tag，作为范围边界 |
| ARMOR | 292 | 推测 ARMOR_GAINED_THIS_GAME 追踪的护甲值来自 ARMOR 的变化 |

## 值语义

**类型**：数值（推测）

| 值 | 含义 |
|----|------|
| 正整数值 | 本局累计获得的护甲量 |

从名称推断值类型为数值，记录本局游戏中累计获得的护甲总量。具体值的维护逻辑客户端未暴露。
