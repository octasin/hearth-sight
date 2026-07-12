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

`type` 决定消费端的通用处理——值的计算语义和搜索行为。

| type | subtype | 计算语义 | 搜索行为 |
|------|---------|---------|---------|
| `number` | — | 数值 | `=` `>` `<` `>=` `<=` `n-m` `n\|m` `null` `n?` |
| `enum` | — | 单值标签 | `=` `!` |
| `enum_set` | — | 多值集合 | `∈` `∉` |
| `boolean` | — | 真/假 | `true` `false` |
| `string` | `plain` | 单语言文本 | 子串、精确、前缀、正则 |
| | `locale` | 多语言文本 | 同上，跨 zhCN + enUS |
| `id` | `card_id` | 卡牌引用 | 数值比较，展示可穿透引用链 |
| | `deck_id` | 套牌引用 | 数值比较 |
| | `subset_id` | 子集引用 | 数值比较 |

## source 维度

`source` 描述字段值从哪些数据源获取、如何组合。详见「数据源组合」节。

> ⚠ **source 格式待讨论。** 预计方向：
> - source 是数组，每个元素描述一个数据入口
> - 每个入口含数据源标识（tag ID / card_raw 列 / set 字段）和组合 op（`direct` / `check` / `fill`）
> - 多入口默认 AND，enum_set 默认 fill
> - 集合动态构造（关键词、种族）通过 source 子类型 dispatch，不占用 type 的 `special` 分支

## 与其它文件的关系

| 文件 | 关系 |
|------|------|
| `tag_registry.toml` | source 通过 tag_id 引用，搜索不再直接读 tag_registry |
| `card_registry.toml` | source 通过列名引用 card_raw / card_locale / card_text |
| `set_registry.toml` | set 派生字段（系列名、is_standard 等）通过 source.set 引用 |
| PG 表 | source 映射到具体表和列，搜索层不感知表结构 |
