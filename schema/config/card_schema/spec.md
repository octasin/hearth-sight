# card_schema — 卡牌字段定义

`card_schema.toml` 是卡牌可查询/可展示属性的单一真相源，驱动 PG VIEW / MATERIALIZED VIEW `card_field` 的 SQL 生成。搜索、筛选、API 字段列表、详情面板、表格列定义统一从此文件读取字段定义。

## 定位

- **人手编写**，非管道产出。声明"一张卡有哪些字段、每个字段的数据从哪里来"
- **跨层合约**：VIEW 生成、web 搜索、详情面板、表格视图、API 字段列表都以此为唯一入口
- **取代** 搜索层当前分散的字段定义：`card_fields` 硬编码表、合成字段展开逻辑、tag_registry 的 type 映射

## 文件与表的关系

一个 `card_schema.toml` 对应 PG VIEW / MATERIALIZED VIEW `card_field`。名称硬编码，不在 TOML 中配置。

**开发/测试环境**使用 VIEW（`CREATE OR REPLACE VIEW`），改 card_schema.toml 后重新生成立即可查，无需记着刷新。

**生产环境**使用 MATERIALIZED VIEW（`CREATE MATERIALIZED VIEW`），管道写入所有基表后执行并 REFRESH。刷新策略见 `specs/pipeline/card_field/spec.md`。

## 顶层结构

```toml
# tag 类型注册 — 本文件所有 source="tag" 引用的 tag 类型
[tag_types]
48 = "number"      # COST
199 = "enum"       # CLASS
200 = "enum"       # CARDRACE
202 = "enum"       # CARDTYPE
251 = "boolean"    # BATTLEGROUNDS
321 = "boolean"    # COLLECTIBLE
362 = "card_id"    # HERO_POWER
476 = "bitfield"   # MULTI_CLASS_GROUP

# 字段定义 — section 名 = PG 列名（ASCII），label = 中文显示名
[fields.cost]
label = "费用"
type = "number"
aliases = ["费用", "COST", "cost"]
source = { source = "tag", id = 48, default = 0 }
description = "法力值消耗"

[fields.is_bg_available]
label = "酒馆战棋可用"
type = "boolean"
sources = [
  [{ source = "tag", id = 202, in = ["MINION"] }, { source = "tag", id = 251 }],
]
guard = [
  [{ source = "tag", id = 362, via = [{ tag = 362, reverse = true }] }],
]

[fields.classes]
label = "职业"
type = "enum_set"
special = "class"

[fields.name]
label = "名称"
type = "locale"
aliases = ["name", "名称"]
source = { source = "card_data", id = "card_raw.name" }

[fields.collectible]
label = "可收藏"
type = "boolean"
aliases = ["collectible", "可收藏"]
source = { source = "tag", id = 321 }

[fields.keywords]
label = "关键字"
type = "id_set"
special = "keyword"
aliases = ["关键字", "keyword"]

[fields.ref_keywords]
label = "引用关键字"
type = "id_set"
special = "ref_keyword"
aliases = ["引用关键字", "ref_keyword"]

[fields.race]
label = "种族"
type = "id_set"
special = "race"
aliases = ["种族", "race"]
```

`[tag_types]` 和 `[fields.<col_name>]` 两级结构。`col_name` 必须匹配 `[a-zA-Z_][a-zA-Z0-9_]*`（合法 PG 标识符，不加双引号）。消费者加载后构建 `{col_name: FieldDef}` 映射。

## 字段属性

| 属性 | 必须 | 类型 | 说明 |
|------|------|------|------|
| `label` | 是 | string | 中文显示名，UI 搜索提示、详情面板表头 |
| `type` | 是 | string | 数据类型，见 type 枚举 |
| `aliases` | 否 | list\<string\> | 搜索别名（应含中文名） |
| `source` | 见下 | — | 数据来源。与 `sources` / `special` 三选一 |
| `sources` | 见下 | — | 复数来源。与 `source` / `special` 三选一 |
| `special` | 见下 | string | 引擎计算。与 `source` / `sources` 三选一 |
| `description` | 否 | string | 字段含义描述 |
| `guard` | 否 | — | 字段适用性门禁，结构同 boolean sources |

section 名即 PG 列名（ASCII 标识符），`label` 即 UI 显示名。`source` / `sources` / `special` 三者互斥，必须恰好提供一个。格式详见 `combo.md` 和 `special.md`。

## tag_types 注册

`[tag_types]` 声明本文件所有 `source = "tag"` 引用的 tag 的类型。值必须是以下之一：

`number` / `boolean` / `enum` / `bitfield` / `card_id` / `deck_id` / `subset_id` / `tag_id`

加载时校验：所有 `source = "tag"` 条目的 `id` 必须在 `[tag_types]` 中有对应条目，否则报错退出。

## type 枚举

`type` 决定字段值的计算语义和 PG 列类型。

| type | PG 类型 | 计算语义 |
|------|---------|---------|
| `number` | `int` | 数值 |
| `enum` | `int` | 单值枚举（消费端按需查 lookup table 翻译） |
| `enum_set` | `int[]` | 枚举值集合（消费端按需查 lookup table 翻译） |
| `label_set` | `text[]` | 自定义标签集合（非枚举，如"树人""小鬼"） |
| `boolean` | `boolean` | 真/假 |
| `string` | `text` | 单语言文本 |
| `locale` | `locale_text` | 多语言文本（14 locale） |
| `id` | `int` | 引用 ID |

## VIEW 生成

列名 = section 名（已是 ASCII 标识符），PG 类型 = type → PG 映射。`locale` 直接映射为 `locale_text` 复合列。翻译规则详见 `specs/pipeline/card_field/spec.md`。

## source 维度

`source` 描述字段值从哪些数据源获取、如何组合。

### 来源类型映射

source 入口指向 tag 或 card_data。引擎查 `[tag_types]` 或 `card_registry.toml` 得到条目的类型：

| 来源 | 条目的 type | 求值行为的 source 类型 | 说明 |
|------|-----------|---------------------|------|
| **tag** | `number` | `number` | tag_value 即数值 |
| | `boolean` | `boolean` | true/false 判读方式由 tag_registry 的 `bool_kind` 决定（eq1 或 ge1），card_schema 不存 |
| | `enum` | `enum` | tag_value 查 `metadata.<enum_ref>.values` → 名字 |
| | `bitfield` | `enum_set` | 拆 bit，每位查 `metadata.<bit_enum>.values` → 名字入 set |
| | `card_id` / `deck_id` / `subset_id` / `tag_id` | `number` | 引用 ID，比较走数值 |
| **card_data** | `string` | `string` | 列值即文本 |
| | `locale_string` | `locale` | 多语言文本，列值即 locale_text |

> 多 source 入口的值如何合并到字段，见 `combo.md`。动态值集（keyword / race / class / set / standard / wild）见 `special.md`。

## 与其它文件的关系

| 文件 | 关系 |
|------|------|
| `tag_registry.toml` | tag 的 enum_ref / bit_enum / bool_kind / keyword_name / race_id 等元数据，求值时查 |
| `card_registry.toml` | card_data source 通过路径引用 card_raw / card_text 列 |
| `set_registry.toml` | standard / wild special 字段求值时查 |
| PG | `card_raw` / `card_tag` / `card_text` → VIEW 基表；`card_field` VIEW → 搜索入口 |
