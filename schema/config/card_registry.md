# card_registry — 数据格式

`card_registry.toml` 是 CARD asset 字段注册表。管道自动扫描 CARD 字段并确定 `type` / `storage`，人补充中文名和别名。格式约定是管道和搜索注册表的共享契约。

## 顶层结构

```toml
[metadata]
version = "36.0.0.246003"
core_hash = "41b34d7c"

[fields.m_ID]
type = "number"
storage = "card_raw.dbf_id"

[fields.m_name]
type = "locale_string"
storage = "card_raw.name"
name = "名称"
aliases = ["name"]
```

顶层节顺序：`[metadata]` → `[fields.<name>]`。

## `[metadata]` 节

| 字段 | 类型 | 说明 |
|------|------|------|
| `version` | string | 管道上次处理的 `version_name`。管道写入，人不修改 |
| `core_hash` | string | 管道上次处理的 `core_hash`。管道写入，人不修改 |

## `[fields.<field_name>]` 节

field_name 是 CARD asset 中的原始字段名（如 `m_ID`、`m_noteMiniGuid`、`m_textInHand`）。

段内字段分两类：管道字段（type + storage）在前，人工字段（name + aliases + description）在后。

### 管道字段（管道全量覆盖）

| 字段 | 类型 | 来源 | 说明 |
|------|------|------|------|
| `order` | int | 管道按 CARD asset 字段序编号 | 字段排序权重，从 0 开始自增 |
| `type` | string | 管道按规则推断 | 数据类型，见 type 枚举 |
| `storage` | string | 硬编码映射表 | DB 存储路径，格式 `表.列` 或 `表.列.jsonb键` |

### 人工字段（人可编辑）

| 字段 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `name` | string | `""` | 中文显示名。**缺失或空字符串 = 不在搜索/UI 中暴露** |
| `aliases` | list\<string\> | 缺失 | 搜索别名 |
| `description` | string | 缺失 | 字段含义描述 |

### type 枚举

| 值 | 含义 | CARD asset 原始形态 | 搜索行为 |
|----|------|---------------------|---------|
| `locale_string` | 多语言文本 | dict（含 `m_locValues`） | 字符串匹配，跨 locale |
| `string` | 单字符串 | str；或 int 但字段名以 `Event` 结尾（管道已转为事件名） | 字符串匹配 |
| `number` | 数值 | int（非 `Event` 结尾） | 数值比较 |

### storage 格式

```
card_raw.<column>              → card_raw 表的独立列（含 locale_text 复合列，如 `card_raw.name`）
card_raw.data.<key>            → card_raw.data JSONB 中的键
card_text.<column>             → card_text 表的独立列（需 locale JOIN）
```

## 读写规则

- **管道写入**：`type` + `storage` 每次全量覆盖。`name` — 新字段写 `""`，已有字段若非空则保留。`aliases` + `description` — 旧 TOML 中已有非空值则保留，否则不写（key 缺失）
- **人写入**：只能修改 `name` / `aliases` / `description`。`name` 设为 `""` = 该字段不在 UI 暴露
- **字段增删**：CARD asset 中已消失但旧 TOML 中存在的字段 → 保留不动。CARD 中新增的字段 → 追加
- **原子写入**：先写 `.tmp`，`os.replace()` 替换

## TOML 格式约定

- fields key 不带引号：`[fields.m_ID]`
- 适用时才存在的字段不写空字符串占位（`aliases`、`description`）。`name` 始终存在，默认 `""`
