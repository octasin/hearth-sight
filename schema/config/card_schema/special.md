# card_schema special

## 定位

`special` 是 `[[fields]]` 上的字段级属性，与 `source`/`sources` 互斥。声明 `special` 的字段，其值由引擎全权计算，人手不在 TOML 中逐条定义 source 入口。

```toml
[[fields]]
name = "关键字"
type = "id_set"
special = "keyword"

[[fields]]
name = "引用关键字"
type = "id_set"
special = "ref_keyword"
```

合法 `special` 值由引擎硬编码。`type` 列声明该 special 的产出类型，引擎加载时校验，不匹配则报错。

## special 值一览

| special | field type | PG 列类型 | 行为 |
|---------|-----------|----------|------|
| `keyword` | `enum_set` | `int[]` | 扫 card_tag 中满足 `NOT is_reference OR is_power_keyword` 且 `value >= 1` 的 tag_id 入 set |
| `ref_keyword` | `id_set` | `int[]` | 扫 card_tag 中 `is_reference = TRUE` 且 `value >= 1` 的 tag_id 入 set |
| `race` | `enum_set` | `int[]` | tag 200 → race_id + 所有 card_race 的 value = 1 → race_id，按 `card_race.sort_order` 排序 |
| `class` | `enum_set` | `int[]` | CASE 分支：IF tag_476 > 0 THEN bitmask(476) ELSE tag_199。存 class 的 TAG_CLASS enum value，翻译由消费端按需查 `tag_enum` |
| `set` | `id` | `int` | `card_raw.set_id`。翻译由消费端按需查 `tag_enum`（`TAG_CARD_SET` / `s_cardSetNames`） |
| `standard` | `boolean` | `boolean` | `card_raw.set_id` IN `set_registry` 中 `is_standard = true` 的集合 |
| `wild` | `boolean` | `boolean` | `card_raw.set_id` IN `set_registry` 中 `is_wild = true` 的集合 |

---

## keyword — 具有关键字

### 语义

卡牌自身拥有该关键字机制（如"嘲讽"随从自身带嘲讽）。筛选条件 `NOT is_reference OR is_power_keyword`——排除了仅引用不具有关键字的记录，保留既引用又具关键字的记录。同一 `tag_id` 可同时出现在 keyword 和 ref_keyword 中。

列中存 `tag_id`（`int[]`），不存关键字名。名字按请求 locale 现场查 `keyword_text` 表翻译。理由：

- `keyword_text.name` 是 `locale_text`（14 locale），VIEW 无法静态绑定单个 locale
- 消费端（搜索、详情面板）总是需要翻译步骤——搜索做 `name→tag_id` 反向映射，详情面板查 `text`/`ref_text`
- 存 `int[]` 让翻译只在一个方向发生（`tag_id→name`），免去 `name→tag_id` 反查的非唯一和 locale 绑定问题

### 计算规则

对每一张卡，查 `card_tag` 表，条件 `NOT is_reference OR is_power_keyword`，按 `keyword_text.sort_order` 排序：

```
SELECT ct.tag_id
FROM card_tag ct
JOIN keyword_text kt ON ct.tag_id = kt.tag_id
WHERE ct.dbf_id = <当前卡>
  AND (ct.is_reference = FALSE OR ct.is_power_keyword = TRUE)
  AND ct.value >= 1
ORDER BY kt.sort_order
```

`tag_id` 数组直接作为列值，去重。不关心 tag 在 tag_registry 中的类型。

### 数据依赖

- PG `card_tag` 表 — `dbf_id`, `tag_id`, `origin_value`, `value`, `ref_value`, `is_reference` 列
- PG `keyword_text` 表 — `tag_id`, `sort_order` 列（仅排序用，不取 name）

### 消费端翻译

```
SELECT tag_id, (name)."<locale>", (text)."<locale>", (ref_text)."<locale>"
FROM keyword_text
WHERE tag_id = ANY($1)   -- $1 = keywords 列值 {190, 208}
```

搜索层启动时加载 `keyword_text` → 构造 `{name: tag_id}` 反向映射，查询时 `190 = ANY(keywords)`，不涉及 keyword_text 表。

### 边界

- `value = 0` 或卡上无该 `tag_id` 的记录 → 不贡献
- 新关键字加入 `keyword_text` 表 → 对 card_field VIEW 无影响（VIEW 只读 card_tag），搜索层重载反向映射即可

---

## ref_keyword — 引用关键字

### 语义

卡牌效果文本中提及（引用）但自身不一定拥有的关键字。如"战吼：使一个友方随从获得**嘲讽**"——此卡引用了嘲讽关键字。

与 `keyword` 有条件重叠：`is_reference = TRUE` 且 `is_power_keyword = TRUE` 的 tag 同时出现在两个 set 中（卡牌既具有又引用该关键字），否则各自独立。

### 计算规则

对每一张卡，查 `card_tag` 表，按 `keyword_text.sort_order` 排序：

```
SELECT ct.tag_id
FROM card_tag ct
JOIN keyword_text kt ON ct.tag_id = kt.tag_id
WHERE ct.dbf_id = <当前卡>
  AND ct.is_reference = TRUE
  AND ct.value >= 1
ORDER BY kt.sort_order
```

`tag_id` 数组直接作为列值，去重。消费端翻译与 `keyword` 相同——按需查 `keyword_text`。

### 数据依赖

- PG `card_tag` 表 — `dbf_id`, `tag_id`, `origin_value`, `value`, `ref_value`, `is_reference` 列
- PG `keyword_text` 表 — `tag_id`, `sort_order` 列（仅排序用）

### 边界

- `is_reference = TRUE` 且 `is_power_keyword = TRUE` → 该 `tag_id` 同时出现在 `keywords` 和 `ref_keywords` 两个 set 中（卡牌既具有又引用）
- `is_reference = TRUE` 且 `is_power_keyword = FALSE` → 仅出现在 `ref_keywords`

---

## race — 种族

### 语义

卡牌的种族归属。对齐游戏 `EntityBase.GetRaces()` 的逻辑：主种族（tag 200）+ 多种族标记（isRaceTags）。列中存 `race_id`（`int[]`），按 `card_race.sort_order` 排序。名字由消费端按需查 `card_race` 表翻译。

### 计算规则

对每一张卡：

1. 取 `tag 200`（CARDRACE）的值，若 `> 0` 则 `race_id` 入 set
2. 遍历 `card_race` 表所有条目，若该卡的 `tag_{race.tag_id} >= 1` → 对应 `race_id` 入 set
3. UNION 去重后按 `sort_order, race_id` 排序

```sql
-- 主种族
SELECT ct.value AS race_id, crace.sort_order
FROM card_tag ct
JOIN card_race crace ON ct.value = crace.race_id
WHERE ct.dbf_id = <当前卡> AND ct.tag_id = 200
  AND ct.value > 0

UNION

-- 多种族标记
SELECT crace.race_id, crace.sort_order
FROM card_race crace
JOIN card_tag ct ON ct.tag_id = crace.tag_id
WHERE ct.dbf_id = <当前卡> AND ct.value >= 1

ORDER BY sort_order, race_id
```

### 数据依赖

- PG `card_tag` 表 — tag 200 + 所有 isRaceTags
- PG `card_race` 表 — `race_id`, `tag_id`, `sort_order`
- PG `tag_enum` 表 — `WHERE enum_class='TAG_RACE' AND variant='s_raceNames'`（消费端翻译 name）
- 不依赖 `tag_registry.toml`

### 消费端翻译

```
SELECT value AS race_id, (label)."<locale>"
FROM tag_enum
WHERE enum_class = 'TAG_RACE' AND variant = 's_raceNames'
  AND value = ANY($1)
ORDER BY value
```

详情面板用 card_field 返回的 `int[]` 查 `tag_enum.label` 展示。排序由 `card_race.sort_order` 提供——详情面板也可以先 JOIN card_race 拿 sort_order 再排。

搜索层启动时从 `tag_enum` 加载 `{label_zhCN: value}` 反向映射（`WHERE enum_class='TAG_RACE' AND variant='s_raceNames'`），`种族:海盗` → `race_id = ANY(race)`。

### 边界

- tag 200 = 0 且所有 isRaceTags 均为 0/不存在 → 空 set（无种族）
- tag 200 = 26（ALL）→ set 中仅含 ALL
- 多种族：tag 200 + 一个或多个 isRaceTag = 1 → set 包含多个 race_id，按 `sort_order, race_id` 排序

---

## class

### 计算规则

```
IF tag_476 > 0 THEN
    对 tag_476 在 tag_enum 中做 bitmask 展开（`TAG_CLASS` / `s_classNames`），
    `(value & (1 << (value - 1))) > 0` → value 入 set
ELSE
    取 tag_199 的值，value 入 set
```

列中存 `int[]`（TAG_CLASS 的 enum value），不存名字。翻译由消费端按需查 `tag_enum`。

### 数据依赖

- PG `tag_enum` 表 — `WHERE enum_class='TAG_CLASS' AND variant='s_classNames'`
- `card_tag` 表 — tag 476 + tag 199

### 消费端翻译

```
SELECT value, (label)."<locale>"
FROM tag_enum
WHERE enum_class = 'TAG_CLASS' AND variant = 's_classNames'
  AND value = ANY($1)
ORDER BY value
```

### 边界

- tag_476 > 0 且 tag_199 也有值：忽略 tag_199，走 bitmask 路径
- tag_476 = 0 且 tag_199 = 0/不存在 → 空 set

---

## set

### 计算规则

取 `card_raw.set_id`，直接作为列值（`int`）。

### 数据依赖

- `card_raw` 表 — `set_id` 列

### 消费端翻译

```
SELECT value, (label)."<locale>"
FROM tag_enum
WHERE enum_class = 'TAG_CARD_SET' AND variant = 's_cardSetNames'
  AND value = $1
```

### 边界

- `set_id` 为 NULL → 字段 absent（该卡不属于任何已知系列）

---

## standard / wild

### 计算规则

- `standard`：`card_raw.set_id` IN 启动时从 `set_registry.toml` 收集的 `is_standard = true` 的 set_id 集合
- `wild`：`card_raw.set_id` IN `is_wild = true` 的 set_id 集合

### 数据依赖

- `set_registry.toml` — `[set.<id>].is_standard` / `[set.<id>].is_wild` 布尔标记
- `card_raw` 表 — `set_id` 列

### 边界

- 一个系列可以同时是 standard 和 wild（当前标准系列也是狂野合法系列）
- `set_id` 在 set_registry 中不存在 → 两个字段均为 absent

---

## 与 source/sources 的互斥校验

引擎加载 `card_schema.toml` 时对每个字段做互斥检查：

| 组合 | 结果 |
|------|------|
| 仅有 `special` | ✓ |
| 仅有 `source` | ✓ |
| 仅有 `sources` | ✓ |
| `special` + `source` | ❌ 报错 |
| `special` + `sources` | ❌ 报错 |
| `source` + `sources` | ❌ 报错（combo.md 已定义） |
| 三者全无 | ❌ 报错（字段必须有数据来源） |

---

## special × type 校验表

引擎加载时校验 `special` 值与 `field.type` 的匹配：

| special | 合法 type |
|---------|----------|
| `keyword` | `enum_set` |
| `ref_keyword` | `enum_set` |
| `race` | `enum_set` |
| `class` | `enum_set` |
| `set` | `id` |
| `standard` | `boolean` |
| `wild` | `boolean` |

不匹配 → 加载时报错退出。

---

## 待决

- `standard` / `wild` 是否需要合成一个 `format` 字段（`enum_set`，值可能是 `["standard", "wild", "twist", ...]`），而不是两个独立的 boolean
