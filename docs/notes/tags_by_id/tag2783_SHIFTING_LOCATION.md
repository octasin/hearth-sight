# SHIFTING_LOCATION (2783)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无客户端消费代码、无 dbf 记录、无字符串

## 机制

从名称推断：此 tag 可能与"可变地点"（Shifting Location）机制有关——推测用于标记一个地标（Location）或实体具有可变/轮换的特性。客户端代码中未发现任何 HasTag/GetTag/SetTag 引用，dbf 中无记录。所有行为由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：643）
```csharp
SHIFTING_LOCATION = 2783,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHIFTING_MINION | 2780 | 同系列 SHIFTING_* 命名模式 |
| SHIFTING_WEAPON | 2781 | 同系列 |
| SHIFTING_SPELL | 2782 | 同系列 |
| SHIFTING_TOP | 2784 | 同系列 |
| SHIFTING | 2785 | 同系列——可能是通用的"可变"标记 |
| LOCATION | 1971 | 名称关联——控制地标类型 |

## dbf 数据

无 dbf 记录。
