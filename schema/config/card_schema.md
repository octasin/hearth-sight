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

## source 维度

`source` 描述字段值从哪些数据源获取、如何组合。

### 单 source → 字段值

字段声明一个 `type`，source 入口指向一个 registry 条目（tag / card 列 / set 字段）。引擎查 registry 拿到条目的类型，按以下矩阵确定如何产出一个值：

#### field.type = number

| source type | 行为 |
|-------------|------|
| tag `scalar` | 值即 tag_value |
| tag `unknown` | 同 scalar |
| card `number` | 值即列值 |

#### field.type = enum

| source type | 行为 |
|-------------|------|
| tag `enum` | tag_value 查 valueMask → 名字 |
| tag `scalar` | tag_value 查 metadata.values → 名字 |

#### field.type = enum_set（多 source）

| source type | 行为 |
|-------------|------|
| tag `bool` | value ≥ 1 → tag.name 入 set |
| tag `enum` | tag_value 查 valueMask → 名字入 set |
| tag `bitfield` | 拆 bit，每位查 valueMask → 名字入 set |

#### field.type = boolean（多 source，AND）

| source type | 行为 |
|-------------|------|
| tag `bool` | value ≥ 1 → 条件通过 |
| tag `scalar` | tag_value op 指定值 → 条件通过 |

#### field.type = string / locale_string

| source type | 行为 |
|-------------|------|
| card `string` | 值即列值 |
| card `locale_string` | 值即列值（按 locale 选择） |

#### field.type = id

| source type | 行为 |
|-------------|------|
| tag `card_id` | 值即 tag_value（dbf_id） |
| tag `deck_id` | 值即 tag_value |
| tag `subset_id` | 值即 tag_value |

### 多 source 组合 — 待讨论

> ⚠ 待讨论：
> - 多 tag_source 时如何区分 op（AND `check` / OR `fill`）— 由 field.type 隐式决定，还是 source 入口显式声明？
> - enum_set 和 boolean 的多 source 行为是否需要 source 入口自身的条件字段（`ne` / `ge`）？
> - 动态值集（keyword / race）的 dispatch 如何表达

## 与其它文件的关系

| 文件 | 关系 |
|------|------|
| `tag_registry.toml` | source 通过 tag_id 引用，搜索不再直接读 tag_registry |
| `card_registry.toml` | source 通过列名引用 card_raw / card_locale / card_text |
| `set_registry.toml` | set 派生字段（系列名、is_standard 等）通过 source.set 引用 |
| PG 表 | source 映射到具体表和列，搜索层不感知表结构 |
