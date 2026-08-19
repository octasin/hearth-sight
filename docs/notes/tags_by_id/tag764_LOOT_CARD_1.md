# LOOT_CARD_1 (764)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 () | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：LOOT_CARD_1（战利品卡牌 1）推测用于标记地下城/冒险模式中的可选战利品卡牌。与 LOOT_CARD_2、LOOT_CARD_3 成组出现，可能用于区分不同的战利品选项。客户端代码不可得，写入由服务端控制。无 dbf 记录表明此 tag 不是通过卡牌静态配置的。

## 代码引用

### GAME_TAG.cs — 枚举定义（行 667）

```csharp
LOOT_CARD_1,
```

注：GAME_TAG.cs 中 LOOT_CARD_1 无显式值赋值，按 C# 枚举自动递增规则从前一个显式值 RECRUIT = 763 递增得到 764。

## 关联 tag

相邻枚举值组成战利品卡牌标记组：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOOT_CARD_2 | 765 | 同一战利品卡牌标记组，推测标记第二个战利品选项 |
| LOOT_CARD_3 | 766 | 同一战利品卡牌标记组，推测标记第三个战利品选项 |

其他关联无法从客户端代码确认。
