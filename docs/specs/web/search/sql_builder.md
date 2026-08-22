# sql_builder — 结构化条件 → 参数化 SQL

纯函数。输入见 `condition.md`，输出参数化 WHERE + params dict。

## 函数签名

```python
def build_where(
    groups: list[list[Condition]],
    version_id: int,
) -> tuple[str, dict]:
    """→ (where_clause, params)。where_clause 不含 WHERE 关键字。"""
```

## dispatch

按 `cond["kind"]` 一级派发，handler 内按 `cond["type"]` 二级派发：

```python
_handlers = {
    "fulltext":   _build_fulltext,
    "tag":        _build_tag,
    "tag_raw":    _build_tag_raw,
    "card_asset": _build_card_asset,
    "composite":  _build_composite,
    "special":    _build_special,
}
```

## 通用约定

- 用户值走 psycopg2 `%(name)s` 参数绑定，禁止字符串拼接
- base table `card_asset_data cr`，`WHERE cr.version_id = %(version_id)s`
- 按需 LEFT JOIN `card_text ct`（有 fulltext 或 special string 条件时才 JOIN）
- tag 条件走 EXISTS 子查询，不直接 JOIN card_tag 到 FROM

## 各 kind SQL 规则

### fulltext

```sql
(
  (cr.m_name ->> 'zhCN') ILIKE %(p)s
  OR (cr.m_name ->> 'enUS') ILIKE %(p)s
  OR (ct.plain_text ->> 'zhCN') ILIKE %(p)s
  OR (ct.plain_text ->> 'enUS') ILIKE %(p)s
  OR cr.m_noteminiguid ILIKE %(p_guid)s
  [OR cr.m_id = %(p_dbf)s]  -- 仅当 value.isdigit()
)
```

### tag: number

```sql
EXISTS (
  SELECT 1 FROM card_tag t{tag_id}
  WHERE cr.version_id = t{tag_id}.version_id AND cr.m_id = t{tag_id}.dbf_id
  AND t{tag_id}.tag_id = {tag_id} AND ...
)
```

| atom.op | SQL |
|---------|-----|
| `in` (negated=false) | `t{tag_id}.value IN (%(p1)s, ...)` + `IS NULL` 当 values 含 None |
| `in` (negated=true) | `NOT (t{tag_id}.value IN (%(p1)s, ...))` + `IS NOT NULL` 当 values 含 None |
| `gt` / `gte` / `lt` / `lte` (negated=false) | `t{tag_id}.value {op} %(p)s` |
| `gt` / `gte` / `lt` / `lte` (negated=true) | 数学等价翻转：`NOT (>5)` → `<=5` |
| `between` (negated=false) | `t{tag_id}.value BETWEEN %(p1)s AND %(p2)s` |
| `between` (negated=true) | `NOT (t{tag_id}.value BETWEEN %(p1)s AND %(p2)s)` |

### tag: label

LabelAtom `{negated, labels: [str]}`。SQL builder 负责标签名→数值翻译（查 registry 枚举映射），然后按 `label_mode` 分叉：

**enum**

每个 LabelAtom 的 `labels` → 一组数值。negated=false → `IN`，negated=true → `NOT IN`。

```sql
EXISTS (
  SELECT 1 FROM card_tag t{tag_id}
  WHERE cr.version_id = t{tag_id}.version_id AND cr.m_id = t{tag_id}.dbf_id
  AND t{tag_id}.tag_id = {tag_id}
  AND t{tag_id}.value {IN / NOT IN} (%(p1)s, ...)
)
```

内层 tuple AND 多条 label：单值 enum 字段 AND 多个不同值永远为空集（一张卡不能同时是法术又是英雄），对 bitfield 有意义。

**bitfield**

每个 `labels` → 对应 bit 位的位检测。negated=false → 位为 1，negated=true → 位为 0。

```sql
EXISTS (
  SELECT 1 FROM card_tag t{tag_id}
  WHERE cr.version_id = t{tag_id}.version_id AND cr.m_id = t{tag_id}.dbf_id
  AND t{tag_id}.tag_id = {tag_id}
  AND ((t{tag_id}.value >> {vid-1}) & 1) = {1 or 0}
  AND ((t{tag_id}.value >> {vid-1}) & 1) = {1 or 0}
  ...
)
```

### tag: boolean

```sql
EXISTS (
  SELECT 1 FROM card_tag t{tag_id}
  WHERE cr.version_id = t{tag_id}.version_id AND cr.m_id = t{tag_id}.dbf_id
  AND t{tag_id}.tag_id = {tag_id} AND t{tag_id}.value = {1 or 0}
)
```

**组合规则**：boolean `sources`（OR of AND groups）中**每个 entry 独立生成
一个 EXISTS 子查询**，同一 AND group 内 `AND` 连接、group 间 `OR`——不做
self-JOIN 合并。理由：`card_tag` 一行只有一个 `(dbf_id, tag_id, value)`，
一行不可能同时 `tag_id = 48` 又 `tag_id = 199`（2026-07-31 终决，多次辩论后
与纯 EXISTS 路线同定）。

### tag_raw

同 tag: number，区别在于 label_mode 不做枚举翻译——`labels` 直接当数值 ID 用。

### card_asset: number

同 tag: number 的 SQL 规则，区别是直接读列而非 EXISTS 子查询：

```sql
cr.{db_column} {IN / > / BETWEEN ...} %(p)s
```

### card_asset: string

StringAtom `{negated, format, value}`。

| format | negated=false | negated=true |
|--------|--------------|-------------|
| `substring` | ILIKE %(p)s | NOT ILIKE %(p)s |
| `exact` | = %(p)s | != %(p)s |
| `regex` | ~ %(p)s | !~ %(p)s |

```sql
cr.{db_column} {op} %(p)s
```

### card_asset: locale_string

规则同 card_asset: string，差异在 locale 展开：

```sql
-- locale=None → zhCN + enUS
((cr.{db_column})."zhCN" {op} %(p)s OR (cr.{db_column})."enUS" {op} %(p)s)

-- locale 指定
(cr.{db_column})."{locale}" {op} %(p)s
```

### composite

LabelAtom `{negated, labels: [str]}` + `sources` 数组。`labels` 中的标签名匹配 `sources` 中的 name，命中后生成对应 tag 的 EXISTS。

```sql
(
  EXISTS (SELECT 1 FROM card_tag t{id1}
    WHERE cr.version_id = t{id1}.version_id AND cr.m_id = t{id1}.dbf_id
    AND t{id1}.tag_id = {id1} AND t{id1}.value = 1)
  OR EXISTS (SELECT 1 FROM card_tag t{id2} ...)
  OR ...
)
```

negated=true → 外层包 `NOT (...)`。

### special

按 `field_key` 二次 dispatch：

| field_key | type | SQL |
|-----------|------|-----|
| `classes` | label | tag 199 enum 匹配 OR tag 476 bitmask 展开；标签含"中立"时排除多职业卡 |
| `race` | label | tag 200 enum 匹配 OR race 布尔 tag 展开 |
| `keywords` | label | `card_tag` WHERE `tag_id IN (...)` AND `is_power_keyword = true` |
| `ref_keywords` | label | `card_tag` WHERE `tag_id IN (...)` AND `is_reference = true` |
| `set` | label | `cr.m_id IN (SELECT dbf_id FROM card_set WHERE set_id IN (...))` |
| `standard` | boolean | set_id IN standard_set_ids |
| `wild` | boolean | set_id IN wild_set_ids |
| `plain_text` | locale_string | 同 card_asset: locale_string，走 `card_text ct` |

label type 使用 LabelAtom（negated per-atom + labels: [str]），string/locale_string type 使用 StringAtom（negated + format + value）。

## JOIN 检测

| 条件 | JOIN |
|------|------|
| fulltext 或 special string（card_text） | `LEFT JOIN card_text ct ON cr.version_id = ct.version_id AND cr.m_id = ct.dbf_id` |
| 其他 | 无需额外 JOIN（tag 走 EXISTS） |
