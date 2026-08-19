# CAN_SUMMON_MAXPLUSONE_MINION (390)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：此 tag 推测控制实体是否能召唤超过最大随从数量的额外随从（CAN_SUMMON_MAXPLUSONE_MINION = "可以召唤最大数量+1的随从"）。可能用于突破战场随从数量上限的效果。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，也无 enum_only 引用。所有逻辑推测在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1193）

```csharp
CAN_SUMMON_MAXPLUSONE_MINION = 390,
```

与 `BURNING = 392` 相邻（行 1195），命名无明显关联。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BURNING | 392 | GAME_TAG.cs 中相邻枚举（390/392），无直接功能关联 |

## 值语义

客户端无数据可供确认。从名称推断为布尔标记——值为 1 时允许召唤超出上限的额外随从。
