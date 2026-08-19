# EXTRA_MINION_DEATHRATTLES_BASE (371)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 控制随从亡语的额外触发次数——基础值部分。与 `EXTRA_DEATHRATTLES_BASE`（882）命名相似但 ID 独立，推测 371 限定于随从亡语（含 "MINION"），而 882 作用于所有亡语类型。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：275）
```csharp
EXTRA_MINION_DEATHRATTLES_BASE = 371,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEATHRATTLE | 217 | 此 tag 控制亡语（217）的额外触发次数 |
| EXTRA_DEATHRATTLES_BASE | 882 | 同类 tag，作用于所有亡语类型的基础额外次数（无 MINION 限定） |
| EXTRA_DEATHRATTLES_ADDITIONAL | 1131 | 同类 tag，推测为额外亡语次数的增量部分 |
