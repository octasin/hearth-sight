# ROOTED (2179)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

## 机制

从名称推断：ROOTED（"扎根"）可能是一个与德鲁伊或自然主题相关的机制标记。推测表示随从"扎根"于场上——可能无法攻击或移动，但获得某种增益效果。也可能是一个未在正式版本中使用或已被弃用的 tag。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，dbf 中无任何记录（无 CARD_TAG、无 KEYWORD_TEXT、无 SUBSET_RULE）。此 tag 在游戏中不可观测。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1947）

```csharp
ROOTED = 2179,
```

## 关联 tag

无明确关联 tag。
