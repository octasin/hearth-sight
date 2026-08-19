# ACTS_LIKE_A_SPELL (561)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：此 tag 推测控制实体是否"表现得像一个法术"（ACTS_LIKE_A_SPELL = "行为类似法术"）。推测用于设计以随从形式存在但行为类似法术的卡牌——例如非随从永久物、地点、或具有法术触发条件的实体。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，也无 enum_only 引用。所有逻辑推测在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：653）

```csharp
ACTS_LIKE_A_SPELL,
```

位于 `TREASURE_DEFINTIONAL_HEALTH`（行 651）与 `EMPOWERED_TREASURE = 646`（行 655）之间。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TREASURE_DEFINTIONAL_HEALTH | 560 | GAME_TAG.cs 中相邻枚举（560/561） |
| EMPOWERED_TREASURE | 646 | GAME_TAG.cs 中相邻枚举（561/646），同为宝藏系统相关 tag |
| SPELL | — | 从名称推断与法术系统关联（"like a spell"） |

## 值语义

客户端无数据可供确认。从名称推断为布尔标记——值为 1 时实体表现得像一个法术。
