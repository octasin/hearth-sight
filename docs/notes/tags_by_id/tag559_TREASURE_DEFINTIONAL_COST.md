# TREASURE_DEFINTIONAL_COST (559)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：此 tag 推测定义宝藏（Treasure）卡牌的基础费用值（DEFINTIONAL 推测为 "definitional" 的拼写变体，即"定义的"）。与 `TREASURE_DEFINTIONAL_ATTACK (558)` 和 `TREASURE_DEFINTIONAL_HEALTH (560)` 成组，三者分别定义宝藏卡牌的攻击力、费用和生命值的基础属性。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，也无 enum_only 引用。所有逻辑推测在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：649）

```csharp
TREASURE_DEFINTIONAL_COST,
```

紧随 `TREASURE = 557` 和 `TREASURE_DEFINTIONAL_ATTACK` 之后，三者同属宝藏系统的属性定义 tag 组。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TREASURE | 557 | 宝藏系统的主标记 tag，TREASURE_DEFINTIONAL_* 系列的基础 |
| TREASURE_DEFINTIONAL_ATTACK | 558 | GAME_TAG.cs 中相邻，同属宝藏属性定义组 |
| TREASURE_DEFINTIONAL_HEALTH | 560 | GAME_TAG.cs 中相邻，同属宝藏属性定义组 |

## 值语义

客户端无数据可供确认。从名称推断为数值型——宝藏卡牌的定义费用。
