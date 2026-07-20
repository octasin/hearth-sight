# card_schema codegen — card_schema → SELECT SQL 生成

从 `card_schema.toml` + `card_schema.lock.toml` + `card_registry.toml` 生成 `card_field` VIEW 的 SELECT 子句。编辑器加载 card_schema 后，生成 SQL 是同一工作流的自然延伸——编辑字段 → 预览生成的 SQL → 确认后执行。

生成的 SELECT 子句不含外层 DDL（VIEW / MATERIALIZED VIEW 由人手决定）。

## 输入

| 来源 | 说明 |
|------|------|
| `config/card_schema.toml` | 字段定义 + tag 类型注册 |
| `config/card_schema.lock.toml` | tag 类型与枚举值锁定、系列元数据（bool_kind、enum_ref、standard/wild 判定） |
| `config/card_registry.toml` | card_raw 列定义（用于 `card_data` source 的类型校验） |

## generator.py

```
generate_view_sql(
    schema: dict,
    lock: dict,
    card_registry: dict,
) -> str
    纯函数。入三个 TOML 解析后的 dict，校验，返回 SELECT 子句（不含外层 DDL）。
    不读文件——由调用方负责加载和解析 TOML。
```

### 校验规则

- `source` / `sources` / `special` 互斥
- `type` 与 `special` 匹配（如 `special="keyword"` 必须 `type="enum_set"`）
- `source="tag"` 的 `id` 在 `[tag_types]` 中存在，且其声明的类型与 field type + 运算符组合在 source × field 矩阵中有对应条目（如 tag type=number 不能用于 boolean field 的无运算符 entry——tag type 必须是 boolean）
- `via` hop 的 `tag` 在 `[tag_types]` 中存在且类型为 `card_id`
- bitfield fill 的 bit 位置对应 enum value 在 lock 的 `[tag.enum]` + `tag_enum` 中存在
- `source="card_data"` 的 `id` 必须在 card_registry 中存在，且其注册类型与 entry 语境兼容（如 check 中 number entry → card_registry 类型必须为 number）

不做中间对象。校验通过后直接进入翻译。

内部按翻译规则逐字段生成 SELECT 子句。check 语境中的 enum 值、bitfield 掩码以及 standard/wild 的 set_id 列表在生成时内联到 SQL 中。enum 标签（label）不再内联——`enum` / `enum_set` 列存原始 int，翻译由消费端查 `tag_enum` 完成。

---

## SQL 翻译规则

翻译时需要的 tag 元数据从 `card_schema.lock.toml` 取。check 语境中的 enum 值、bitfield 掩码以及 standard/wild 的 set_id 列表内联到 SQL 中。enum 标签翻译走运行时 `tag_enum` JOIN（special 字段）或消费端查 `tag_enum`（常规 enum/enum_set 字段），不在 SQL 中硬编码 label。

### 类型 → PG 类型

| field type | PG 类型 |
|-----------|---------|
| `number` | `integer` |
| `boolean` | `boolean` |
| `enum` | `integer` |
| `enum_set` | `int[]` |
| `label_set` | `text[]` |
| `string` | `text` |
| `locale` | `locale_text` |
| `id` | `integer` |

### direct — source 单数

**tag → number**：
```sql
COALESCE(
  (SELECT ct.tag_value FROM card_tag ct
   WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}),
  {default}  -- 仅当 source entry 声明了 default 时
)
```
无 `default` 时去掉 COALESCE，tag 不存在则 NULL。

**card_data → string**（card_raw 独立列）：
```sql
cr.{column_name}
```

**card_data → locale**（card_raw locale_text 列）：
```sql
cr.{column_name}
```

**card_data → string**（card_raw.data JSONB 内字段）：
```sql
cr.data ->> '{key}'
```

**tag → boolean**：
```sql
COALESCE(
  (SELECT ct.tag_value FROM card_tag ct
   WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
  ) {bool_op},
  FALSE
)
```
`bool_op` 来自 lock 的 `bool_kind`（`= 1` 或 `>= 1`）。tag 不存在时 COALESCE 退至 FALSE。

**tag → enum**：
```sql
(SELECT ct.tag_value FROM card_tag ct
 WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id})
```
列中存 `int`（原始 tag_value），标签由消费端按需查 `tag_enum` 翻译。

### check — boolean sources（OR of AND groups）

每个 AND group 内的 entry 用 AND 连接，group 之间用 OR 连接。整个表达式作为 boolean 列。

**boolean tag（无运算符）**：
```sql
EXISTS(SELECT 1 FROM card_tag ct
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
    AND ct.tag_value {bool_op})  -- bool_op 来自 lock 的 bool_kind（= 1 或 >= 1）
```

**number tag + ge/le/in**：
```sql
EXISTS(SELECT 1 FROM card_tag ct
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
    AND ct.tag_value >= {ge} AND ct.tag_value <= {le})  -- ge/le 组合为区间
```
```sql
EXISTS(SELECT 1 FROM card_tag ct
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
    AND ct.tag_value IN ({v1}, {v2}, ...))  -- in = 离散值
```

**enum tag + in**（含 not）：
```sql
EXISTS(SELECT 1 FROM card_tag ct
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
    AND ct.tag_value IN ({v1}, {v2}, ...))  -- in 的值写为对应的整数（从 lock 的 enum 值反查）
```

**bitfield tag + in**：
```sql
EXISTS(SELECT 1 FROM card_tag ct
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
    AND (ct.tag_value & {mask}) > 0)  -- mask = 所有 in 值的 bit 掩码之和（1 << bit_pos）
```

**card_data number + ge/le/in**：
```sql
cr.{column_name} >= {ge} AND cr.{column_name} <= {le}
```
```sql
cr.{column_name} IN ({v1}, {v2}, ...)
```

**card_data string + in**：
```sql
cr.{column_name} IN ('{v1}', '{v2}', ...)
```

> `card_data` 在 check 语境下只允许引用 card_raw 独立列（有明确 PG 类型），禁止 JSONB 路径访问。JSONB 中需要参与 check 的字段应先抽取为独立列。

`not = true` → 整个条件前加 NOT（tag entry 在 EXISTS 前加，card_data entry 在表达式前加）。

### fill — 多值 sources（并集）

各 entry 独立贡献值入 set。用 UNION 合并，外层 `ARRAY(SELECT DISTINCT ...)` 去重。

field type 决定值的类型和来源：

- `enum_set`（`int[]`）：entry 贡献枚举整数值，消费端查 `tag_enum` 翻译
- `label_set`（`text[]`）：entry 贡献自定义文本标签，直接展示，不经翻译

**label fill**（boolean tag 满足 → 灌自定义标签）：

`label_set` 字段使用。条件满足时将固定标签文本加入 set：

```sql
SELECT '{label}' FROM card_tag ct
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
  AND ct.tag_value {bool_op}
```
`{label}` 优先用 source entry 显式声明的 `name`，否则 fallback 到 `tags.<id>.name`。

**enum tag fill**（tag_value → 枚举值）：

`enum_set` 字段使用：
```sql
SELECT ct.tag_value FROM card_tag ct
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
  AND ct.tag_value > 0
```

**bitfield tag fill**（按位拆开灌枚举值）：

`enum_set` 字段使用。每 bit 一个独立 UNION 分支：
```sql
SELECT {enum_value} FROM card_tag ct
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
  AND (ct.tag_value & {bit_mask}) > 0
```
`{bit_mask}` = `1 << (bit_position - 1)`，`{enum_value}` = 该 bit 对应的枚举整数值（从 tag_enum 获取，非 label）。

### special — 引擎计算

不为每个 special 设计通用语法，由生成器内置固定 SQL 片段。keyword / race 不依赖 lock 中的 tag 列表——所有取值 JOIN PG lookup table（`keyword_text` / `card_race`），新条目加入表后自动生效。

**keyword**（`special = "keyword"`，field type = `enum_set`）：

列中存 `tag_id`（`int[]`）。对每张卡查 `card_tag`，条件 `NOT is_reference OR is_power_keyword`（只引用不具关键词 → 排除；引用且具关键词 → 保留）。JOIN `keyword_text` 取 `sort_order` 排序：

```sql
ARRAY(SELECT ct.tag_id FROM card_tag ct
  JOIN keyword_text kt ON ct.tag_id = kt.tag_id
  WHERE ct.dbf_id = cr.dbf_id
    AND (ct.is_reference = FALSE OR ct.is_power_keyword = TRUE)
    AND ct.tag_value >= 1
  ORDER BY kt.sort_order)
```

不枚举已知 keyword——`keyword_text` 表中有哪些 tag，card_tag 中有对应记录就入 set。名字由消费端按需查 `keyword_text` 翻译。

**ref_keyword**（`special = "ref_keyword"`，field type = `enum_set`）：

与 keyword 对称，筛选 `is_reference = TRUE`：

```sql
ARRAY(SELECT ct.tag_id FROM card_tag ct
  JOIN keyword_text kt ON ct.tag_id = kt.tag_id
  WHERE ct.dbf_id = cr.dbf_id
    AND ct.is_reference = TRUE
    AND ct.tag_value >= 1
  ORDER BY kt.sort_order)
```

同一 `tag_id` 可同时出现在 keyword 和 ref_keyword 中（`is_reference = TRUE` 且 `is_power_keyword = TRUE`）。

**race**（`special = "race"`，field type = `enum_set`）：

列中存 `race_id`（`int[]`）。两步求并集后按 `card_race.sort_order, race_id` 排序：

1. 主种族——取 tag 200 的值，若 `> 0` 即 `race_id`
2. 多种族标记——遍历 `card_race` 表，卡上有对应 `tag_id >= 1` 则入 set

```sql
ARRAY(
  SELECT ct.tag_value FROM card_tag ct
  JOIN card_race crace ON ct.tag_value = crace.race_id
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 200
    AND ct.tag_value > 0
  UNION
  SELECT crace.race_id FROM card_race crace
  JOIN card_tag ct ON ct.tag_id = crace.tag_id
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_value >= 1
  ORDER BY sort_order, race_id
)
```

名字由消费端按需查 `tag_enum`（`TAG_RACE` / `s_raceNames`）翻译。新种族加入 `card_race` + `tag_enum` 后自动生效，不依赖 lock。

**class**：
```sql
CASE
  WHEN (SELECT ct.tag_value FROM card_tag ct WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 476) > 0
  THEN ARRAY(
    SELECT e.value FROM tag_enum e
    WHERE e.enum_class = 'TAG_CLASS' AND e.variant = 's_classNames'
      AND e.value > 0
      AND (SELECT ct.tag_value FROM card_tag ct WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 476) & (1 << (e.value - 1)) > 0
    ORDER BY e.value
  )
  ELSE ARRAY(
    SELECT ct.tag_value FROM card_tag ct
    WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 199 AND ct.tag_value > 0
  )
END
```
列中存 `int[]`（TAG_CLASS 的 enum value）。名字由消费端按需查 `tag_enum` 翻译，不依赖 lock 内联。

**set**：
```sql
cr.set_id
```
列中存 `set_id`（int）。名字由消费端按需查 `tag_enum`（`TAG_CARD_SET` / `s_cardSetNames`）翻译，不依赖 lock 内联。

**standard**：
```sql
cr.set_id IN ({id1}, {id2}, ...)
```
id 列表为 lock 的 `[set.standard]` 中值为 true 的所有 set_id，内联到 SQL。

**wild**：同上，`[set.wild]`。

### guard — 字段适用性门禁

guard 表达式作为外层 CASE 条件：guard 不满足 → NULL（字段 absent）。

```sql
CASE
  WHEN (guard 表达式) THEN (字段值表达式)
  ELSE NULL
END
```

guard 本身的 SQL 翻译与 boolean sources 完全相同（OR of AND groups）。

### via — 跨卡引用

via 改变 source entry 的求值目标。SQL 中通过额外 JOIN 或子查询实现。

**正向单跳**（`{tag: 362}`）：
在 source entry 所在的查询中，先 JOIN card_tag 取跳转目标 dbf_id，再在目标上求值：
```sql
-- source entry: {source="tag", id=48, ge=7, via=[{tag:362}]}
-- 本卡 tag_362 → 目标卡 → 目标卡上 tag_48 >= 7
EXISTS(
  SELECT 1 FROM card_tag ct_hop
  JOIN card_tag ct_target ON ct_target.dbf_id = ct_hop.tag_value
  WHERE ct_hop.dbf_id = cr.dbf_id AND ct_hop.tag_id = 362
    AND ct_target.tag_id = 48 AND ct_target.tag_value >= 7
)
```

**反向单跳**（`{tag: 362, reverse: true}`）：
找到 tag_362 = 本卡 dbf_id 的卡。反向跳强制 1:1——匹配到多张卡时视为无匹配：
```sql
-- source entry: {source="tag", id=251, via=[{tag:362, reverse:true}]}
-- 找到 tag_362 指向本卡的卡（即英雄）→ 在英雄上检查 tag_251
-- 反向跳 COUNT 校验：匹配到 0 或 >1 张卡 → 整个条件为 false
EXISTS(
  SELECT 1 FROM card_tag ct_ref
  JOIN card_tag ct_target ON ct_target.dbf_id = ct_ref.dbf_id
  WHERE ct_ref.tag_id = 362 AND ct_ref.tag_value = cr.dbf_id
    AND ct_target.tag_id = 251 AND ct_target.tag_value >= 1
    AND (SELECT COUNT(*) FROM card_tag WHERE tag_id = 362 AND tag_value = cr.dbf_id) = 1
)
```

**多级 hop**：每跳增加一个 JOIN。反向 hop 在链中任意位置均追加 COUNT = 1 校验。

**正向跳不做 COUNT 校验**——正向 hop 的 hop tag 本身就是 1:1 关系（每张卡只有一个 tag_362 值），不会出现多匹配。

### guard 中的 via

guard 的 SQL 翻译同样走上述 via 规则。guard 中的 via 与 source entry 中的 via 无区别——都是 OR-of-AND groups 内的条件。

---

## 测试策略

| 对象 | 方式 |
|------|------|
| `generate_view_sql()` | 构造精简 TOML 输入（1-2 个字段覆盖各类型），断言 SQL 字符串包含预期片段 |
| 校验 | 合法/非法 TOML，断言通过或报错信息包含预期关键词 |
| 端到端 | 在测试 PG 中执行生成的 VIEW，对已知卡牌做抽样比对 |
