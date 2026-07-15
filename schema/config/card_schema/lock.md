# card_schema.lock.toml — 外部引用类型与值锁定

`card_schema.lock.toml` 是 card_schema.toml 引用的外部事物（card 列、set、tag）的类型与值契约。编辑器产出，人手不直接编辑。card_schema generator 以此文件为准做类型决策和值翻译，不依赖 tag_registry / set_registry 的类型推断。

## 定位

- **编辑器产出**，非人手编写，非管道产出
- **锁**的是被 card_schema 引用的底层事物的类型和值——tag 是什么类型、枚举有哪些值、哪些系列算标准、card_raw 列是什么类型
- **与 registry 的关系**：registry 是"现状"（管道产出 + 人标注），lock 是"已确认的合约"。registry 变化 → 编辑器标出差异 → 人决策是否更新 lock。lock 不改，generator 不受 registry 变化影响

## 文件位置

```
config/
├── card_schema.toml         # 字段定义
├── card_schema.lock.toml    # 本文件
├── tag_registry.toml        # tag 全量元数据
├── card_registry.toml       # card_raw 列定义
└── set_registry.toml        # 系列元数据
```

## 顶层结构

```toml
# card_raw 列类型
[card]
m_ID = number
name = locale_text
data = jsonb

# 系列值判决 — 只包含已确认的值，缺失即 false/使用 registry
[set.standard]
2 = true
3 = true

[set.wild]
5 = true
6 = true

[set.name]
2 = "经典"

# 枚举注册表 — 自动从 enum_ref 引用收集
[tag.enum]
s_classNames = "TAG_CLASS"
s_cardTypeNames = "TAG_CARDTYPE"

# tag 类型与元数据
[tag.id.48]
type = "number"

[tag.id.199]
type = "enum"
enum_ref = "s_classNames"

[tag.id.251]
type = "boolean"
bool_kind = "ge1"

[tag.id.321]
type = "boolean"
bool_kind = "eq1"

[tag.id.476]
type = "bitfield"
enum_ref = "s_classNames"
```

节顺序：`[card]` → `[set.*]` → `[tag.enum]` → `[tag.id.*]`。

## `[card]` 节

锁定 `card_raw` / `card_text` 中可能被 card_schema `source = "card_data"` 引用的列及其 PG 类型。card_locale 已废弃——多语言文本以 `locale_text` 复合列内联在 card_raw 中。

| 类型 | PG 类型 | 说明 |
|------|---------|------|
| `number` | `integer` | 数值 / ID |
| `text` | `text` | 单语言文本 |
| `locale_text` | `locale_text` | 多语言复合类型 |
| `jsonb` | `jsonb` | JSON 数据，card_schema 中通过路径引用内部字段 |

card_registry.toml 是自动生成文件，列类型由规则约束，lock 中的 `[card]` 节从 card_registry 初始化后即稳定。card_registry 版本更新导致列增减或类型变化时，编辑器标出差异。

## `[set.*]` 节

锁定 card_schema `special = "set"` / `special = "standard"` / `special = "wild"` 所依赖的系列值判决。

### `[set.standard]` / `[set.wild]`

set_id → bool 映射。只包含已确认的条目，缺失等价于 `false`。

### `[set.name]`

set_id → string 映射。仅包含人手动覆盖的名称，缺失时 generator 回退到 set_registry 的值。

### 编辑规则

- **初始化**：从 set_registry 提取当前 `is_standard` / `is_wild` / `name` 状态写入 lock
- **变更**：人在编辑器修改 set_registry 的上述字段 → 编辑器标出差异 → 人确认后更新 lock
- **不自动同步**：set_registry 变化不自动反映到 lock

## `[tag.enum]` 节

枚举注册表，声明被 `[tag.id.*]` 引用的 variant → enum_class 映射。自动生成，无需人手维护——编辑器扫描所有 `enum_ref` / `bit_enum` 值，收集对应的 variant 名，从 tag_enum 表或 tag_registry metadata 获取 enum_class。

```toml
[tag.enum]
s_classNames = "TAG_CLASS"
s_raceNames = "TAG_RACE"
s_rarityNames = "TAG_RARITY"
```

`<variant>` 直接作为 `[tag.id.*]` 中 `enum_ref` / `bit_enum` 的值（如 `enum_ref = "s_classNames"`）。generator 由此查 `tag_enum` 表获取全部枚举值和 14 locale 标签。

### 编辑规则

- **初始化**：编辑器扫描 `[tag.id.*]` 所有 `enum_ref` / `bit_enum` 值，自动写入
- **变更**：card_schema 新增/删除引用 variant 的 tag → 编辑器自动增删对应条目
- **无人手维护**：本节完全由编辑器根据引用关系自动管理

## `[tag.id.<id>]` 节

锁定单个 tag 的类型和元数据。`<id>` 为 tag_id 整数。

### 字段

| 字段 | 必须 | 类型 | 说明 |
|------|------|------|------|
| `type` | 是 | string | tag 类型，见类型枚举 |
| `bool_kind` | `type="boolean"` 时 | string | 布尔判读方式：`"eq1"` 或 `"ge1"` |
| `enum_ref` | `type="enum"` 或 `type="bitfield"` 时 | string | variant 名（如 `"s_classNames"`），对应 `tag_enum.variant` |

### type 枚举

| type | 语义 |
|------|------|
| `number` | 数值，tag_value 即值 |
| `boolean` | 布尔，判读方式由 `bool_kind` 决定 |
| `enum` | 枚举（单选），值翻译引用 `enum_ref` |
| `bitfield` | 位域（按位展开），值翻译引用 `enum_ref` |
| `card_id` | 卡牌引用 |
| `deck_id` | 套牌引用 |
| `subset_id` | 子集引用 |
| `tag_id` | tag 引用 |

### 编辑规则

- **初始化**：从 tag_registry 提取 tag 类型和元数据写入 lock
- **变更**：人在编辑器修改 tag_registry 中对 tag 的类型标注 → 编辑器标出差异 → 人确认后更新 lock
- **不自动同步**：tag_registry 中 tag 类型的标注变化不自动反映到 lock
- **覆盖触发**：lock 更新后，编辑器扫描 card_schema 中引用该 tag 的字段，标红类型不兼容的条目

## 校验规则

generator 加载 lock 时做以下校验，不通过 → fatal：

- `[card]` 中所有值必须为合法 card 类型
- `[set.standard]` / `[set.wild]` 的值必须为 boolean
- `[tag.id.*]` 的 `type` 必须在类型枚举内
- `type = "boolean"` 必须有 `bool_kind`，其他 type 禁止有 `bool_kind`
- `type = "enum"` / `type = "bitfield"` 必须有 `enum_ref`，且 `enum_ref` 值必须在 `[tag.enum]` 中存在
- `type = "number"` / `card_id` / `deck_id` / `subset_id` / `tag_id` 禁止有 `bool_kind` 和 `enum_ref`
- card_schema 中所有 `source = "tag"` 的 `id` 必须在 `[tag.id.*]` 中存在
- card_schema 中所有 `source = "card_data"` 引用的列必须在 `[card]` 中存在
- card_schema 中所有 `special = "set"` / `"standard"` / `"wild"` → `[set.*]` 的对应条目必须可读（值缺失 → 回退 registry，不报错）

## 与 card_schema.toml 的关系

| 方向 | 说明 |
|------|------|
| card_schema 新增字段引用新 tag | 编辑器自动将 tag 注册写入 lock（首次引用即锁定） |
| card_schema 删除字段不再引用某 tag | lock 中 tag 条目保留不删（可能被其他字段引用），编辑器清理孤儿条目 |
| editor 更新 lock 的 tag 类型 | 编辑器扫描 card_schema，标出受影响字段（如 tag 从 boolean 变 number，但字段声明 type="boolean"） |
