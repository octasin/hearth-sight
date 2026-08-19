# ALTERNATE_CHAPTER_VO (1334)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"ALTERNATE_CHAPTER_VO" 可能用于控制冒险模式章节的替代语音。拆解名称："CHAPTER" 指向冒险模式章节，"VO" = Voice Over（配音），"ALTERNATE" 表示有替代/备选版本。推测此 tag 标记某个冒险章节使用替代配音——可能因不同条件（如英雄选择、难度、语言版本）触发不同的对话线。

此 tag 的枚举值 1334 位于 1300+ 区段，与冒险模式相关 tag（如 HERO_FLYING 1293、COPIED_BY_KHADGAR 1326）相邻。客户端无代码引用，dbf 无记录，行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1031）
```csharp
ALTERNATE_CHAPTER_VO = 1334,
```

## 关联 tag

无明确关联 tag。
