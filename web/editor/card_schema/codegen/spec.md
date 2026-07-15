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
  card_schema_path: str,
  lock_path: str,
  card_registry_path: str,
) -> str
  读三个 TOML，校验，返回 SELECT 子句（不含外层 DDL）。
```

### 校验规则

- `source` / `sources` / `special` 互斥
- `type` 与 `special` 匹配（如 `special="keyword"` 必须 `type="enum_set"`）
- `source="tag"` 的 `id` 在 `[tag_types]` 中存在，且其声明的类型与 field type + 运算符组合在 source × field 矩阵中有对应条目（如 tag type=number 不能用于 boolean field 的无运算符 entry——tag type 必须是 boolean）
- `via` hop 的 `tag` 在 `[tag_types]` 中存在且类型为 `card_id`
- enum_set fill 入口的 `name`（如有）被 lock 的 type 支持
- `source="card_data"` 的 `id` 必须在 card_registry 中存在，且其注册类型与 entry 语境兼容（如 check 中 number entry → card_registry 类型必须为 number）

不做中间对象。校验通过后直接进入翻译。

内部按翻译规则逐字段生成 SELECT 子句。`tag_types` 和 lock 的 enum 标签、bit 映射在生成时内联到 SQL 中。

---

## SQL 翻译规则

翻译时需要的 tag 元数据从 `card_schema.lock.toml` 取，**直接内联到生成的 SQL 中**（CASE 表达式、VALUES 子句等），不依赖运行时的 Python 对象。

### 类型 → PG 类型

| field type | PG 类型 |
|-----------|---------|
| `number` | `integer` |
| `boolean` | `boolean` |
| `enum` | `text` |
| `enum_set` | `text[]` |
| `string` | `text` |
| `id_set` | `int[]` |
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

**tag → enum**：
```sql
(SELECT CASE ct.tag_value
  WHEN 0 THEN NULL
  WHEN {v1} THEN '{label1}'
  WHEN {v2} THEN '{label2}'
  ...
  ELSE '!UNKNOWN:' || ct.tag_value::text
END FROM card_tag ct
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id})
```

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

### fill — enum_set sources（并集）

各 entry 独立贡献名字入 set。用 UNION 合并，外层 `ARRAY(SELECT DISTINCT ...)` 去重。

**boolean tag fill**（tag_value 满足 → 灌名）：
```sql
SELECT '{tag_name}' FROM card_tag ct
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
  AND ct.tag_value {bool_op}
```
名字优先用 source entry 显式声明的 `name`，否则 fallback 到 `tags.<id>.name`。

**enum tag fill**（tag_value → 枚举名）：
```sql
SELECT CASE ct.tag_value
  WHEN {v1} THEN '{label1}'
  WHEN {v2} THEN '{label2}'
  ...
  ELSE '!UNKNOWN:' || ct.tag_value::text
END FROM card_tag ct
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
  AND ct.tag_value > 0
```

所有 enum 翻译的 CASE 统一加 `ELSE '!UNKNOWN:' || ct.tag_value::text`。dbf 里出现 DLL 枚举之外的 tag_value（设计师打错、版本差异等）时，输出 `!UNKNOWN:156` 而非静默 NULL——不崩溃、可搜索、可溯源。管道日志记 warn 统计 `!UNKNOWN:` 出现次数，不阻断。

**bitfield tag fill**（按位拆开灌名）：
```sql
SELECT '{bit_name}' FROM card_tag ct
WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id}
  AND (ct.tag_value & {bit_mask}) > 0
```
每 bit 一个独立 UNION 分支。`{bit_mask}` = `1 << (bit_position - 1)`。

### special — 引擎计算

不为每个 special 设计通用语法，由生成器内置固定 SQL 片段。keyword / race 不依赖 lock 中的 tag 列表——所有取值 JOIN PG lookup table（`keyword_text` / `card_race`），新条目加入表后自动生效。

**keyword**（`special = "keyword"`，field type = `id_set`）：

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

**ref_keyword**（`special = "ref_keyword"`，field type = `id_set`）：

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

**race**（`special = "race"`，field type = `id_set`）：

列中存 `race_id`（`int[]`）。两步求并集后按 `card_race.sort_order, race_id` 排序：

1. 主种族——取 tag 200 的值，若 `> 0` 且 `≠ 26`（ALL），即 `race_id`
2. 多种族标记——遍历 `card_race` 表，卡上有对应 `tag_id = 1` 则入 set

```sql
ARRAY(
  SELECT ct.tag_value FROM card_tag ct
  JOIN card_race cr ON ct.tag_value = cr.race_id
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 200
    AND ct.tag_value > 0 AND ct.tag_value != 26
  UNION
  SELECT cr.race_id FROM card_race cr
  JOIN card_tag ct ON ct.tag_id = cr.tag_id
  WHERE ct.dbf_id = cr.dbf_id AND ct.tag_value >= 1
  ORDER BY sort_order, race_id
)
```

名字由消费端按需查 `card_race` 翻译。新种族加入 `card_race` 表后自动生效，不依赖 lock。

**class**：
```sql
CASE
  WHEN (SELECT ct.tag_value FROM card_tag ct WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 476) > 0
  THEN ARRAY(SELECT DISTINCT className FROM (
    -- bitfield 展开 tag 476
    SELECT '{class_name}' WHERE (SELECT ct.tag_value FROM card_tag ct WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 476) & {bit_mask} > 0
    UNION ALL ...
  ) t)
  ELSE ARRAY(SELECT DISTINCT className FROM (
    -- tag 199 enum 翻译
    SELECT CASE ct.tag_value WHEN {v} THEN '{name}' ... ELSE '!UNKNOWN:' || ct.tag_value::text END
    FROM card_tag ct WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 199
  ) t)
END
```

**set**：
```sql
CASE cr.set_id
  WHEN {id1} THEN '{name1}'
  WHEN {id2} THEN '{name2}'
  ...
END
```
set_id → name 映射从 lock 的 `[set.name]` 取，未锁定的 set_id 回退到 set_registry。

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
找到 tag_362 = 本卡 dbf_id 的那些卡：
```sql
-- source entry: {source="tag", id=251, via=[{tag:362, reverse:true}]}
-- 找到 tag_362 指向本卡的卡（即英雄）→ 在英雄上检查 tag_251
EXISTS(
  SELECT 1 FROM card_tag ct_ref
  JOIN card_tag ct_target ON ct_target.dbf_id = ct_ref.dbf_id
  WHERE ct_ref.tag_id = 362 AND ct_ref.tag_value = cr.dbf_id
    AND ct_target.tag_id = 251 AND ct_target.tag_value >= 1
)
```

**多级 hop**：每跳增加一个 JOIN。

**1:1 约束**：SQL 中跳转解析出 0 行 → EXISTS 返回 false / 子查询返回 NULL；>1 行 → EXISTS 仍为 true（需额外防范？反向跳可能匹配多张卡）。生成器在 via 链的最后一跳外不做 COUNT 校验——PG 层面不做 1:1 强制，逻辑正确性由 TOML 作者保证。

### guard 中的 via

guard 的 SQL 翻译同样走上述 via 规则。guard 中的 via 与 source entry 中的 via 无区别——都是 OR-of-AND groups 内的条件。

---

## 测试策略

| 对象 | 方式 |
|------|------|
| `generate_view_sql()` | 构造精简 TOML 输入（1-2 个字段覆盖各类型），断言 SQL 字符串包含预期片段 |
| 校验 | 合法/非法 TOML，断言通过或报错信息包含预期关键词 |
| 端到端 | 在测试 PG 中执行生成的 VIEW，对已知卡牌做抽样比对 |
