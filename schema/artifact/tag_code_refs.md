# tag_code_refs — 数据格式

`artifacts/tag_code_refs.toml` 是 tag 的 C# 源码引用索引。管道全量生成，API 和编辑器只读。

不存储代码内容——代码在 `artifacts/full_cs/*.cs` 中。本文件只存引用（文件路径 + 行号范围 + 标题），消费端按需读取。

## 文件位置

`artifacts/tag_code_refs.toml`

## 顶层结构

```toml
[metadata]
version = "36.0.0.245258"
core_hash = "5a4d5605..."
generated_at = "2026-07-16T12:00:00"

[48]
[[48.sections]]
file = "GAME_TAG.cs"
lines = [203]
snippet_start = 200
snippet_end = 206
title = "GAME_TAG.cs — enum definition"

[[48.sections]]
file = "Actor.cs"
lines = [3230, 3245]
snippet_start = 3225
snippet_end = 3265
title = "Actor.cs — UpdateMercenaryLevelTextMesh()"
```

顶层节顺序：`[metadata]` → `[<tag_id>]`（按 tag ID 升序）。

没有引用的 tag 不出现（不写 `[<tag_id>]` section）。

## `[metadata]` 节

| 字段 | 类型 | 说明 |
|------|------|------|
| `version` | string | 游戏版本名（如 `"36.0.0.245258"`） |
| `core_hash` | string | 核心文件 hash，与 PG version 表一致 |
| `generated_at` | string | ISO 8601 生成时间 |

## `[<tag_id>]` 节

key 为 tag ID 整数的 TOML bare key（`[48]`）。每个 section 为 `[[<tag_id>.sections]]` 数组表。

### section 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `file` | string | 源文件名（如 `"GAME_TAG.cs"`） |
| `lines` | array\<int\> | 命中行行号列表（1-based）。单次命中为 `[35]`，合并后为 `[35, 36]` |
| `snippet_start` | int | 片段起始行号（1-based） |
| `snippet_end` | int | 片段结束行号（1-based） |
| `title` | string | 人类可读的片段标题（如 `"Actor.cs — UpdateMercenaryLevelTextMesh()"`） |

消费端读取代码：`artifacts/full_cs/<file>` 的 `[snippet_start-1 : snippet_end]` 行。

## TOML 格式约定

- tag ID 为 bare key：`[48]`
- sections 为 `[[48.sections]]` 数组表，同一 tag 的多个 section 连续排列
- 同一文件内相邻命中（间距 ≤ 2 行）合并为一条 section
