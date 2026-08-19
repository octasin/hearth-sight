# ADDITIONAL_PLAY_REQS_1 (515)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 定义卡牌的"附加打出条件 1"（Additional Play Requirements 1）。在炉石中，卡牌可能有基本的打出条件（如费用、职业限制），以及额外的条件（如"如果你控制一个野兽"、"如果你的手牌中有龙"等）。推测 ADDITIONAL_PLAY_REQS_1 和 ADDITIONAL_PLAY_REQS_2 用于在 dbf 中配置这些附加条件，由服务端在出牌时验证。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1317）

```csharp
// Token: 0x04010C0D RID: 68621
ADDITIONAL_PLAY_REQS_1 = 515,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ADDITIONAL_PLAY_REQS_2 | 516 | 同系列 tag——附加打出条件 1 和 2 成对出现，用于配置多个附加条件 |
