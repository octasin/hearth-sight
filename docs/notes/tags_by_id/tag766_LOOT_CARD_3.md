# LOOT_CARD_3 (766)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 () | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：LOOT_CARD_3（战利品卡牌 3）推测用于标记地下城/冒险模式中的第三个可选战利品卡牌。与 LOOT_CARD_1（764）、LOOT_CARD_2（765）成组出现。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行 671）

```csharp
LOOT_CARD_3,
```

注：GAME_TAG.cs 中 LOOT_CARD_3 无显式值赋值，按 C# 枚举自动递增规则从 LOOT_CARD_2 (765) 递增得到 766。

## 关联 tag

同一战利品卡牌标记组：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOOT_CARD_1 | 764 | 同一战利品卡牌标记组，推测标记第一个战利品选项 |
| LOOT_CARD_2 | 765 | 同一战利品卡牌标记组，推测标记第二个战利品选项 |
