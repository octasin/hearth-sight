# tag_registry — 数据格式

`tag_registry.toml` 是 tag 定义注册表。管道自动发现和验证 tag 数据，人通过编辑器标注 type/name 等字段。格式约定是管道和编辑器的共享契约。

## 顶层结构

```toml
[metadata]
version = "36.0.0.245258"
core_hash = "5a4d5605..."

[metadata.class]
1 = "死亡骑士"
2 = "德鲁伊"

[metadata.class.fallback]
13 = "WHIZBANG"

[tags.48]
name = "法力值消耗"
type = "scalar"
game_tag_name = "COST"
aliases = ["cost", "COST"]
status = "done"
first_seen_version = "35.6.2.244584"
card_count = 35314
```

顶层节顺序：`[metadata]` → `[metadata.<key>]` → `[metadata.<key>.fallback]` → `[tags.<id>]`。

## `[metadata]` 节

| 字段 | 类型 | 说明 |
|------|------|------|
| `version` | string | 管道上次处理的 `version_name`。编辑器不修改此值 |
| `core_hash` | string | 管道上次处理的 `core_hash`。编辑器不修改此值 |

## `[metadata.<key>]` 节

key 为 8 个枚举 key 之一：`class`、`minion_type`、`rarity`、`card_type`、`spell_school`、`premium`、`role`、`mercenary_faction`。

**结构**：两层键值对。读时合并 `{**fallback, **values}`，values 优先。

### `[metadata.<key>]`（values 层）

管道每轮全量覆盖，跟最新游戏数据。`enum_extractor` + `GameStrings.cs` + `GLOBAL.txt` → 直接写入。

### `[metadata.<key>.fallback]`（fallback 层）

保护层。管道自动维护 + 人可编辑：

- **管道写入**：首次运行 → fallback 全抄 values。后续每轮 → values 中消失的值追加到 fallback（不删已有条目）。见 `spec.md` Step 4。
- **人工写入**：人可修改 fallback 中的值。管道只追加不覆盖，人工编辑天然安全。

## `[tags."<id>"]` 节

id 为 tag ID 数字的字符串形式（如 `"48"`）。来源：GAME_TAG 枚举 ∪ CARD_TAG asset。TOML 中写为 bare key：`[tags.48]`。

段内字段分两类：人工字段（人通过编辑器修改）在前，自动字段（管道计算）在后。

### 人工字段（人可编辑）

| 字段 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `name` | string | `""` | 标注名，优先于 game_tag_name |
| `type` | string | `"unknown"` | 数据类型，见 type 枚举 |
| `enum_ref` | string | 缺失 | `type = "enum"` 时指向 metadata key |
| `bit_enum` | string | 缺失 | `type = "bitfield"` 时指向 metadata key |
| `description` | string | 缺失 | tag 含义描述 |
| `bool_kind` | string | 缺失 | 仅 `type = "bool"` 时存在。`"undecided"`（默认）/ `"eq1"`（=1 为 true）/ `"ge1"`（≥1 为 true） |
| `acknowledged` | list | 缺失 | `[dbf_id, ...]`，人已确认无问题的卡牌 ID 列表，管道校验时排除这些卡的所有 tag 值 |

### 自动字段（管道派生，人不编辑）

| 字段 | 类型 | 来源 | 说明 |
|------|------|------|------|
| `game_tag_name` | string | GAME_TAG.cs | C# 枚举名。CARD_TAG-only 无此字段 |
| `aliases` | list\<string\> | 管道生成 | 搜索别名列表，由 `game_tag_name.lower()`、`game_tag_name.upper()`、`f"tag{id}"` 自动组合。人可通过编辑器增删 |
| `status` | string | 管道状态机 | 见 status 枚举 |
| `first_seen_version` | string | 管道 | 首次收录版本 |
| `card_count` | int | card_tag 表 | 持有该 tag 的卡牌数 |
| `review_reason` | string | 管道 | 仅 `status = "review"` 时存在 |
| `keyword_name` | string | KEYWORD_TEXT asset | 关键字显示名（如"嘲讽"）。字段存在即为关键字，缺失则不是 |
| `keyword_text` | string | KEYWORD_TEXT asset | 关键字规则描述（如"敌人必须攻击该随从"） |
| `race_id` | int | CARD_RACE asset | TAG_RACE 枚举值，用于多种族解码 |


### type 枚举

| 值 | 含义 |
|----|------|
| `unknown` | 未标注 |
| `scalar` | 标量数值 |
| `bool` | 0:=false；1:=true。>1时，具体语义由 `bool_kind` 决定，默认 `undecided` |
| `enum` | 枚举，配合 `enum_ref` |
| `bitfield` | 位域，配合 `bit_enum` |
| `card_id` | 卡牌 ID 引用 |
| `deck_id` | 套牌 ID 引用 |
| `subset_id` | 子集 ID 引用 |
| `tag_id` | tag ID 引用 |
| `entity_id` | 实体 ID 引用 |

### bool_kind 枚举

| 值 | 含义 |
|----|------|
| `undecided` | 未决定。取值 ≥1 解析为 true（同 `ge1`），≥2 时额外 log warn |
| `eq1` | `=1` 为 true，其他值（含 ≥2）为 false |
| `ge1` | `>=1` 为 true |

### status 枚举

| 值 | 含义 |
|----|------|
| `new` | 本版本首次出现，type = unknown |
| `pending` | 之前版本就存在，type 仍为 unknown |
| `done` | type 已标注，值校验通过 |
| `retired` | 已从所有来源消失 |
| `review` | 需复核（类型违背 / 引用完整性违规 / retired 复用） |

## 读写规则

- **人写入**（编辑器）：只能修改人工字段。改 type 为 `unknown` = 放弃标注。改 type 为具体值 = 标注完成
- **管道写入**：自动字段全程覆盖（`aliases` 例外：管道每次重新生成基础列表 + 保留人额外加入的条目，去重）。人工字段（`name`/`type`/`enum_ref`/`bit_enum`/`bool_kind`/`description`/`acknowledged`）——管道只对新 tag 赋默认值，对已有 tag 保留现有值
- **原子写入**：先写 `.tmp`，`os.replace()` 替换

## TOML 格式约定

- tags key 不带引号：`[tags.48]`
- metadata key 为数字 bare key：`1 = "死亡骑士"`
- 适用时才存在的字段不写空字符串占位（`enum_ref`、`bit_enum`、`bool_kind`、`review_reason`、`acknowledged`、`keyword_name`、`keyword_text`、`race_id`）
