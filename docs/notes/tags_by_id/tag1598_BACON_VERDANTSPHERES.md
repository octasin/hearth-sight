# BACON_VERDANTSPHERES (1598)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> **三无 tag**——无代码、无 dbf、无字符串

## 机制

从名称推断：BACON 前缀表明此 tag 与 Battlegrounds（酒馆战棋）模式相关。VERDANTSPHERES（"翠绿法球"）推测为酒馆战棋中某种视觉效果标记或状态标记——可能用于表示某随从或英雄获得了翠绿法球相关的效果。

客户端 4093 个 .cs 文件中无任何对该 tag 的引用——无 HasTag/GetTag/SetTag 消费代码，也无 enum_only 的 GAME_TAG.X 引用。dbf 也无记录。写入和行为完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1937）
```csharp
BACON_VERDANTSPHERES = 1598,
```

## 关联 tag

无明确关联 tag。枚举中前后相邻的 tag 为 FX_DATANUM_3 (3109) 和 METAMORPHOSIS (1644)，无明显逻辑关联。
