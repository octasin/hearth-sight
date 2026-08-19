# NUM_TURNS_IN_HAND (273)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：此 tag 推测记录一张卡牌在手牌中停留的回合数（NUM_TURNS_IN_HAND = "手牌中回合数"）。值推测为递增计数器，每回合开始时 +1。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，也无 enum_only 引用。所有读写逻辑推测在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：945）

```csharp
NUM_TURNS_IN_HAND = 273,
```

与 `NUM_TURNS_IN_PLAY`（行 943，无显式赋值，推测 ID=272）相邻，两者的命名模式一致（NUM_TURNS_IN_*），推测同属实体在不同区域的回合计数系统。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_TURNS_IN_PLAY | 272 | GAME_TAG.cs 中相邻枚举，命名同为 NUM_TURNS_IN_* 模式，推测记录实体在战场上的回合数 |

## 值语义

客户端无数据可供确认。从名称推断为数值型计数器。
