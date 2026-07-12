# card_schema — 卡牌字段定义（待讨论）

`card_schema.toml` 是卡牌可查询/可展示属性的单一真相源。搜索、筛选、API 字段列表、详情面板、表格列定义统一从此文件读取字段定义，不再直接依赖 `tag_registry.toml` 或 `card_registry.toml`。

## 定位

- **人手编写**，非管道产出。card_schema 声明"一张卡有哪些字段、每个字段的数据从哪里来"
- **跨层合约**：web 搜索、详情面板、表格视图、API 字段列表都以此为唯一入口
- **取代** 搜索层当前分散的字段定义：`card_fields` 硬编码表、合成字段展开逻辑（职业/种族）、tag_registry 的 type 映射

## 每个字段的定义

> ⚠ 以下字段结构待讨论确定，当前仅列预期包含的信息。

| 属性 | 说明 |
|------|------|
| `name` | 搜索和 UI 中的显示名 |
| `aliases` | 搜索别名列表 |
| `type` | number / enum / boolean / string |
| `source` | 数据来源，支持跨源组合（tag + card_raw + set + …） |
| `description` | 字段含义描述 |

## 数据源组合

card_schema 的核心能力是描述跨源组合字段——一个字段的值由多个数据源共同决定。例如：

- "酒馆战棋可用随从" = tag(X) AND card_raw.event(Y)
- "职业" = tag(199) + tag(476) bitmask
- "种族" = tag(200) + isRaceTags

简单字段（如"费用" = 单一 tag）走直通映射，不引入额外复杂度。

## 与其它文件的关系

| 文件 | 关系 |
|------|------|
| `tag_registry.toml` | card_schema 引用 tag_id，不再让搜索直接读 tag_registry |
| `card_registry.toml` | card_schema 引用 card_raw 字段，不再让搜索直接读 card_registry |
| `set_registry.toml` | card_schema 引用 set 派生字段（系列名、is_standard 等） |
| PG 表 | card_schema 的 source 声明映射到具体表和列 |
