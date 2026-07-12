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

### source 输入类型

source 入口从 tag_registry / card_registry / set_registry 读取原始数据，但引擎不直接消费 registry 的类型系统。引擎先将其映射为少数几种**输入类型**，再按字段的 `type`（number / boolean / enum_set 等）决定如何合并。

#### tag → 输入类型映射

| tag_registry type | 输入类型 | 形态 | 说明 |
|-------------------|---------|------|------|
| `scalar` | `scalar_value` | int | 一个数字 |
| `unknown` | `scalar_value` | int | 退化同 scalar |
| `bool` | `boolean_flag` | 0→absent, ≥1→present + tag 名 | 布尔标记 |
| `enum` | `named_value` | tag 名 | 查 valueMask 得到单个名字 |
| `bitfield` | `named_set` | tag 名集合 | 拆 bit 查 valueMask 得到多个名字 |
| `card_id` | `card_ref` | dbf_id | 引用另一张卡 |
| `deck_id` | `deck_ref` | deck_id | 引用套牌 |
| `subset_id` | `subset_ref` | subset_id | 引用子集 |
| `tag_id` | `tag_ref` | tag_id | 引用另一个 tag |

#### card → 输入类型映射

| card_registry type | 输入类型 | 形态 | 说明 |
|-------------------|---------|------|------|
| `number` | `scalar_value` | int | 一个数字 |
| `string` | `text` | str | 单语言文本 |
| `locale_string` | `text` + locale 标记 | str | 多语言文本 |

#### set → 输入类型映射

| set 字段 | 输入类型 | 形态 |
|----------|---------|------|
| set name | `named_value` | 系列名 |
| is_standard | `boolean_flag` | 布尔标记 |
| is_wild | `boolean_flag` | 布尔标记 |

#### 输入类型总览

引擎只处理这 6 种输入类型：

| 输入类型 | 形态 | 来源 |
|---------|------|------|
| `scalar_value` | int | tag(scalar/unknown) / card(number) |
| `boolean_flag` | absent | present + tag 名 | tag(bool) / set(bool) |
| `named_value` | 一个名字 | tag(enum) / set(name) |
| `named_set` | 名字集合 | tag(bitfield) |
| `text` | str | card(string/locale_string) |
| `*_ref` | int | tag(card_id/deck_id/subset_id/tag_id) |

### 合并规则 — 待讨论

> ⚠ **合并规则待讨论。** 输入类型 + 字段 type 共同决定如何把多个 source 入口合并成一个字段值：
> - 单 source + field.type = number / string / enum → 值即字段值
> - 多 source + field.type = boolean → 所有 boolean_flag 入口 AND
> - 多 source + field.type = enum_set → boolean_flag/named_value/named_set 各自贡献名字入 set
> - 多 source的 TOML 表达见「数据源组合」节

## 与其它文件的关系

| 文件 | 关系 |
|------|------|
| `tag_registry.toml` | source 通过 tag_id 引用，搜索不再直接读 tag_registry |
| `card_registry.toml` | source 通过列名引用 card_raw / card_locale / card_text |
| `set_registry.toml` | set 派生字段（系列名、is_standard 等）通过 source.set 引用 |
| PG 表 | source 映射到具体表和列，搜索层不感知表结构 |
