# card_schema — 卡牌字段定义

`card_schema.toml` 是卡牌可查询/可展示属性的单一真相源。搜索、筛选、API 字段列表、详情面板、表格列定义统一从此文件读取字段定义，不再直接依赖 `tag_registry.toml` 或 `card_registry.toml`。

## 定位

- **人手编写**，非管道产出。card_schema 声明"一张卡有哪些字段、每个字段的数据从哪里来"
- **跨层合约**：web 搜索、详情面板、表格视图、API 字段列表都以此为唯一入口
- **取代** 搜索层当前分散的字段定义：`card_fields` 硬编码表、合成字段展开逻辑、tag_registry 的 type 映射

## 顶层结构

```toml
[[fields]]
name = "费用"
type = "number"
aliases = ["cost", "COST"]
source = []       # 待讨论
description = "法力值消耗"

[[fields]]
name = "名称"
type = "string"
subtype = "locale"
aliases = ["name"]
source = []       # 待讨论
```

`[[fields]]` 数组，每个元素是一个字段定义。消费者加载时自行构建索引。

## 字段属性

| 属性 | 必须 | 类型 | 说明 |
|------|------|------|------|
| `name` | 是 | string | 搜索和 UI 中的显示名，全局唯一 |
| `type` | 是 | string | 数据类型，见 type 枚举 |
| `subtype` | 否 | string | 子类型，部分 type 需要 |
| `aliases` | 否 | list\<string\> | 搜索别名 |
| `source` | 是 | array | 数据来源。格式待讨论 |
| `description` | 否 | string | 字段含义描述 |

## type 枚举

`type` 决定字段值的计算语义。搜索和展示行为不在本文件定义——见 `specs/web/card_behavior.md`（临时讨论文档）。

| type | subtype | 计算语义 |
|------|---------|---------|
| `number` | — | 数值 |
| `enum` | — | 单值标签 |
| `enum_set` | — | 多值集合 |
| `boolean` | — | 真/假 |
| `string` | `plain` | 单语言文本 |
| | `locale` | 多语言文本 |
| `id` | `card_id` | 卡牌引用 |
| | `deck_id` | 套牌引用 |
| | `subset_id` | 子集引用 |
| | `tag_id` | tag 引用 |

## source 维度

`source` 描述字段值从哪些数据源获取、如何组合。

### 来源类型映射

source 入口指向 tag_registry / card_registry / set_registry 中的条目。引擎查 registry 得到条目的类型，按此表确定该入口在 card_schema 中的语义：

| 来源 | registry type | 映射为 schema type | 说明 |
|------|--------------|-------------------|------|
| **tag** | `scalar` | `number` | tag_value 即数值 |
| | `unknown` | `number` | 退化同 scalar |
| | `bool` | `boolean` | true/false 判读方式由 tag_registry 的 `bool_kind` 决定（eq1 或 ge1 或 undecided），card_schema 不存 |
| | `enum` | `enum` | tag_value 查 `metadata.<enum_ref>.values` → 名字 |
| | `bitfield` | `enum_set` | 拆 bit，每位查 `metadata.<bit_enum>.values` → 名字入 set |
| | `card_id` | `id` + `card_id` | tag_value 是另一个 dbf_id |
| | `deck_id` | `id` + `deck_id` | tag_value 是 deck_id |
| | `subset_id` | `id` + `subset_id` | tag_value 是 subset_id |
| | `tag_id` | `id` + `tag_id` | tag_value 是另一个 tag_id |
| **card** | `number` | `number` | 列值即数值 |
| | `string` | `string` + `plain` | 列值即文本 |
| | `locale_string` | `string` + `locale` | 列值即文本，按 locale 选择 |
| **set** | name 字段 | `string` + `plain` | 系列名 |
| | is_standard | `boolean` | 布尔标记 |
| | is_wild | `boolean` | 布尔标记 |

> 多 source 入口的值如何合并到字段，是组合规则的事，不属于类型映射范畴。

### 多 source 组合 — 待讨论

> ⚠ 待讨论：
> - 多 source 时如何区分 AND / OR — 由 field.type 隐式决定，还是 source 入口显式声明？
> - source 入口是否需要自身条件字段（`ne` / `ge`）？
> - 动态值集（keyword / race）的 dispatch 如何表达

## 与其它文件的关系

| 文件 | 关系 |
|------|------|
| `tag_registry.toml` | source 通过 tag_id 引用，搜索不再直接读 tag_registry |
| `card_registry.toml` | source 通过列名引用 card_raw / card_locale / card_text |
| `set_registry.toml` | set 派生字段（系列名、is_standard 等）通过 source.set 引用 |
| PG 表 | source 映射到具体表和列，搜索层不感知表结构 |
