# tag_registry — 数据格式

`tag_registry.toml` 是 tag 定义注册表。管道自动发现和验证 tag 数据，人通过编辑器标注 type/name 等字段。格式约定是管道和编辑器的共享契约。

## 顶层结构

```toml
[metadata]
version = "36.0.0.245258"
core_hash = "5a4d5605..."

s_classNames = "TAG_CLASS"
s_raceNames = "TAG_RACE"
# 枚举值→标签映射在 PG tag_enum 表中

[tags.48]
name = "法力值消耗"
type = "scalar"
game_tag_name = "COST"
aliases = ["cost", "COST"]
status = "done"
first_seen_version = "35.6.2.244584"
card_count = 35314
```

顶层节顺序：`[metadata]` → `[tags.<id>]`（旧 `[metadata.<key>]` 内联翻译与
`[metadata.<key>.fallback]` 历史值存档已随枚举数据迁入 PG tag_enum 表移除，
见 decisions/implemented/architecture/2026-07-15-tag-enum-single-source.md）。

## `[metadata]` 节

| 字段 | 类型 | 说明 |
|------|------|------|
| `version` | string | 管道上次处理的 `version_name`。编辑器不修改此值 |
| `core_hash` | string | 管道上次处理的 `core_hash`。编辑器不修改此值 |
| `<variant>` | string | 每个 `s_*Names` 变量名 → 对应的 C# enum class 名。例：`s_raceNames = "TAG_RACE"`、`s_classNames = "TAG_CLASS"`。实际枚举值→标签映射存储在 PG `tag_enum` 表中，不内联在此 |

例：

```toml
[metadata]
version = "36.0.3.247416.246003"
core_hash = "d963244f5ec374935aa9f8df1362bfc5"
s_cardSetNames = "TAG_CARD_SET"
s_cardTypeNames = "TAG_CARDTYPE"
s_classNames = "TAG_CLASS"
s_raceNames = "TAG_RACE"
s_rarityNames = "TAG_RARITY"
s_spellSchoolNames = "TAG_SPELL_SCHOOL"
# ... 等
```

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
| `first_seen_version` | string | 管道 + 手动 | 首次收录版本。见下方"first_seen_version 数据来源" |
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
| `scenario_id` | 场景 ID 引用 |
| `ignored` | 已审阅但决定忽略，不追踪值语义，当数值处理 |

### type 标注的性质：解释层，不是存储类型声明

card_tag 的值列（`value` / `ref_value`）底层全是 integer，任何 type 标注下
搜索生成的 SQL 都在 integer 上运算（`>=` / `IN` / `&` …）——**type 标错的
结果是语义错（翻译/比较结果错），不是 SQL 崩溃**。错误防线因此不靠 SQL
失败兜底，而靠管线值校验（类型违背 → `status = "review"`）。

对比 card_asset_registry.toml（card_asset_data 表的存储类型声明）：那里的
type 对应真 PG 列类型（number→integer / string→text / locale_string→
locale_text），消费方按 toml 解读 PG 表，标错即 SQL 报错。两套 registry 的
type 字段同名不同性，勿用同一思维模型对待（card_registry→card_asset_registry
的更名与同源机制考古见 decisions/implemented/architecture/
2026-07-15-tag-enum-single-source.md）。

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

## `first_seen_version` 数据来源

该字段的值是两个数据源取最早版本后，再经人工修正的结果。**不应视为客观事实，仅是最佳估计。**

### 数据源

| 来源 | 覆盖范围 | 说明 |
|------|---------|------|
| `card_tag` 表 | v1 ~ v36，仅实际在卡牌上出现过的 tag | `MIN(version_id)` → `version_name`。覆盖 ~1157 个 tag |
| HearthDb git 历史 | v6 ~ v36，GameTag C# 枚举中出现过的 tag | 遍历 HearthDb 仓库的 `Enums.cs` 每次变更，取 tag_id 首次出现对应的 version_id。覆盖 ~1223 个 tag |

### 合并策略

`first_seen_version = MIN(card_tag_first, hdb_first)`（取更早的版本）。

- 两边都有的 tag：取 MIN
- 仅 `card_tag` 有（389 个，tag_id 309~4818）：直接用 card_tag 数据。这些 tag 不在 HearthDb GameTag 枚举中，多为引擎内部 tag
- 仅 HearthDb 有（HearthDb v6-v26 中引入但从未出现在卡牌上的 tag）：合并后不会出现此情况，因为 `tag_registry` 本身只收录 card_tag 中出现过的 tag

### 人工修正

以下 tag 的 `first_seen_version` 被手动覆盖，因为数据源给出的版本明显不合理：

- **第二种族系列**（40 个，tag_id 2522~2588）：统一设置为 `25.0.0.158725`——该机制最早出现的版本（第二种族·海盗）。card_tag 数据中多数显示为 `36.0.3`（最新版），因为许多种族直到最近才作为"第二种族"出现在卡牌上

人工修正的值可能不精确（例如第二种族机制实际引入版本可能早于或晚于首个实现该机制的 tag），但比原始数据更接近真实。

### 局限性

- HearthDb 仓库最早仅到 v6.0.0，v1~v5 的 tag 无法通过此来源验证
- 部分 tag 未被 HearthDb 收录（不在 GameTag 枚举中），仅有 card_tag 单源数据
- 人工修正依赖领域知识判断（"这个 tag 属于某机制，该机制在版本 X 引入"），可能有误

## 读写规则

- **人写入**（编辑器）：只能修改人工字段。改 type 为 `unknown` = 放弃标注。改 type 为具体值 = 标注完成
- **管道写入**：自动字段全程覆盖（`aliases` 例外：管道每次重新生成基础列表 + 保留人额外加入的条目，去重）。人工字段（`name`/`type`/`enum_ref`/`bit_enum`/`bool_kind`/`description`/`acknowledged`）——管道只对新 tag 赋默认值，对已有 tag 保留现有值
- **原子写入**：先写 `.tmp`，`os.replace()` 替换

## TOML 格式约定

- tags key 不带引号：`[tags.48]`
- metadata key 为 s_*Names 变量名（bare key）：`s_classNames = "TAG_CLASS"`
- 适用时才存在的字段不写空字符串占位（`enum_ref`、`bit_enum`、`bool_kind`、`review_reason`、`acknowledged`、`keyword_name`、`keyword_text`、`race_id`）
