# BACON_TIMEWARP_TOOLTIP (4517)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 18 records (CARD_TAG 17 + KEYWORD_TEXT 1)
> `_query_card_tag.py` → 17 cards

## 机制

在全部 4093 个 .cs 文件中未找到 HasTag/GetTag/SetTag 调用。此 tag 无客户端消费代码，写入和读取由服务端控制。

从名称推断：BACON_TIMEWARP_TOOLTIP 是酒馆战棋中"时间扭曲"（Timewarp）机制的 tooltip 关键词 tag。根据游戏字符串 `GLOBAL_KEYWORD_BACON_TIMEWARP_TEXT`，Timewarp 定义为 "A special shop where unique cards can be purchased for Chronums."（使用 Chronums 购买独特卡牌的特殊商店）。

17 张卡牌在 CARD_TAG 中携带此 tag，1 条 KEYWORD_TEXT 记录用于关键词提示系统的排序和 tag 关联。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2231）
```csharp
BACON_TIMEWARP_TOOLTIP = 4517,
```

客户端无其他消费代码。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 17 | 17 张卡牌携带此 tag，具体值分布需运行 `_query_card_tag.py 4517 --all` 获取 |
| KEYWORD_TEXT | 1 | 关键词提示配置，用于 tooltip 排序和 tag 关联 |

## 关联 tag

无明确关联 tag——客户端代码不可得，名称模式（BACON_*_TOOLTIP）与其他酒馆战棋 tooltip tag 属于同一命名族，但无代码证据证明具体关联。
