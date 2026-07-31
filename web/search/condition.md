# condition — parser/sql_builder 接口协议

parser 的产出、sql_builder 的输入。纯数据结构约定，无实现。

## 顶层

```python
groups: list[list[Condition]]
```

- 内层 list → `AND`
- 外层 list → `OR`
- 空 `groups` → `WHERE TRUE`

## Condition

```
Condition = FulltextCondition | NumberCondition | LabelCondition | BooleanCondition | StringCondition
```

每个 Condition 带 `kind` 和 `type` 字段。sql_builder 按 `kind` dispatch，handler 内部按 `type` 分叉。

## 共用

### values

```
values: tuple[tuple[atom, ...], ...]
```

- 外层 tuple → `OR`（来自 `「」` 内空格拆分）
- 内层 tuple → `AND`（来自 `「」` 内 `&` 拆分）
- 单值和无 `「」` 场景保持此结构，一致性优先

number 的 atom 和 label 的 atom 类型不同（见各节），结构统一。

### resolve（待定）

任意 Condition 可附带 `resolve` 字段，从当前卡牌沿引用 tag 跳到目标卡后再应用 Condition。

```python
"resolve": list[{tag_id: int, direction: "forward" | "backward"}]
```

- `forward`：沿 tag 值指向的 dbf_id 跳转
- `backward`：查哪些卡的 tag 值指向当前卡
- 每个 `tag_id` 的 registry type 必须是 `card_id`
- 列表顺序 = 语法中的 `->` / `<-` 链顺序

```
英雄技能牌->费用:>5
→ {"kind": "tag", "type": "number", "tag_id": 48,
   "values": ((">5",),),
   "resolve": [{"tag_id": 1898, "direction": "forward"}]}
```

> 语法和细节待定。

---

## kind: "fulltext"

```python
{"kind": "fulltext", "value": str}
```

无字段限定。跨名称（zhCN+enUS）、描述（plain_text zhCN+enUS）、GUID 搜索。纯数字 `value` 额外匹配 dbf_id。

---

## kind: "tag"

面向 tag 的字段。走 `card_tag` EXISTS 子查询。

### type: number

```python
{"kind": "tag", "type": "number", "tag_id": int,
 "values": tuple[tuple[NumberAtom, ...], ...]}
```

NumberAtom 内嵌 `negated`，每个 atom 独立控制取反（见末尾 NumberAtom 定义）。

### type: label

```python
{"kind": "tag", "type": "label", "tag_id": int,
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

`label_mode`（enum/bitfield）由 SQL builder 根据 registry type 确定，parser 不区分。LabelAtom 内嵌 `negated`（见末尾定义）。

### type: boolean

```python
{"kind": "tag", "type": "boolean", "tag_id": int, "value": bool}
```

---

## kind: "tag_raw"

`tag{id}` 裸访问。跳过枚举翻译和合成展开，始终数值比较。

```python
{"kind": "tag_raw", "type": "number", "tag_id": int,
 "values": tuple[tuple[NumberAtom, ...], ...]}
```

---

## kind: "card_asset"

直读 `card_asset_data` 列。`db_column` 为 PG 列名（小写）。

### type: number

```python
{"kind": "card_asset", "type": "number", "db_column": str,
 "values": tuple[tuple[NumberAtom, ...], ...]}
```

### type: string

```python
{"kind": "card_asset", "type": "string", "db_column": str,
 "values": tuple[tuple[StringAtom, ...], ...]}
```

### type: locale_string

```python
{"kind": "card_asset", "type": "locale_string", "db_column": str,
 "values": tuple[tuple[StringAtom, ...], ...], "locale": str | None}
```

`locale`：`None` = 跨 zhCN+enUS，否则单一 locale 名。

StringAtom 定义见末尾。

---

## kind: "composite"

`composite_registry` 注册的字段。

```python
{"kind": "composite", "type": "label",
 "values": tuple[tuple[LabelAtom, ...], ...],
 "sources": list[dict]}  # 来自 composite_registry.toml，原样携带
```

`sources` 中每个 `{"source": "tag", "id": int, "name": str}` 对应一个底层 tag。标签名→数值翻译由 SQL builder 完成。

---

## kind: "special"

`special_field_registry` 注册的字段。按 `field_key` 二次 dispatch。

### type: label

```python
{"kind": "special", "type": "label", "field_key": str,
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

### type: boolean

```python
{"kind": "special", "type": "boolean", "field_key": str, "value": bool}
```

### type: string

```python
{"kind": "special", "type": "string", "field_key": str,
 "values": tuple[tuple[StringAtom, ...], ...]}
```

### type: locale_string

```python
{"kind": "special", "type": "locale_string", "field_key": str,
 "values": tuple[tuple[StringAtom, ...], ...], "locale": str | None}
```

`field_key`：`"classes"` / `"race"` / `"keywords"` / `"ref_keywords"` / `"set"` / `"standard"` / `"wild"` / `"plain_text"` / ...

---

## Atom 定义

所有 atom 由 `tuple[tuple[atom, ...], ...]` 承载（外层 OR，内层 AND）。

### NumberAtom

```
NumberAtom = {"op": "in",       "negated": bool, "values": [int | None, ...]}
           | {"op": "gt"|"gte"|"lt"|"lte", "negated": bool, "value": int}
           | {"op": "between", "negated": bool, "low": int, "high": int}
```

`!` 前缀标记取反（`negated: true`），紧贴当前 atom。`|` 是 `in` 的多值语法糖，不产生多个 OR 分支——合并到同一个 `{"op": "in", "values": [...]}`。`null` 被收编进 `in` 的 values 中（Python `None`）。

`~` 替代 `-` 作为范围分隔，避免与负数歧义。

#### 示例

| 写法 | values |
|------|--------|
| `5` | `(({in, false, [5]},),)` |
| `!5` | `(({in, true, [5]},),)` |
| `1\|2\|3` | `(({in, false, [1,2,3]},),)` |
| `!1\|2\|3` | `(({in, true, [1,2,3]},),)` |
| `>5` | `(({gt, false, 5},),)` |
| `!>=5` | `(({gte, true, 5},),)` |
| `1~3` | `(({between, false, 1, 3},),)` |
| `!1~3` | `(({between, true, 1, 3},),)` |
| `null` | `(({in, false, [None]},),)` |
| `!null` | `(({in, true, [None]},),)` |
| `1\|null` | `(({in, false, [1, None]},),)` |
| `!1\|null` | `(({in, true, [1, None]},),)` |
| `「1\|2 >5」` | `(({in, false, [1,2]},), ({gt, false, 5},))` |
| `「1\|2&<5」` | `(({in, false, [1,2]}, {lt, false, 5}),)` |

### LabelAtom

```
LabelAtom = {"negated": bool, "labels": [str, ...]}
```

`|` 合并标签名到 `labels` 数组（语法糖，不产生 OR 分支）。`!` 作用在整个数组上（`negated: true`）。标签名→数值翻译由 SQL builder 完成。

`label_mode`（enum/bitfield）由 SQL builder 按 registry type 判定，parser 不区分。

#### 示例

| 写法 | values |
|------|--------|
| `法师` | `(({false, ["法师"]},),)` |
| `!法师` | `(({true, ["法师"]},),)` |
| `法师\|牧师` | `(({false, ["法师","牧师"]},),)` |
| `!法师\|牧师` | `(({true, ["法师","牧师"]},),)` |
| `「！牧师 ！法师&！战士」` | `(({true, ["牧师"]},), ({true, ["法师"]}, {true, ["战士"]},))` |

### StringAtom

```
StringAtom = {"negated": bool, "format": "substring"|"exact"|"regex", "value": str}
```

无 `|` 合并——每个 atom 一个值。`!` 前缀标记取反。

#### 示例

| 写法 | values |
|------|--------|
| `战吼` | `(({false, substring, "战吼"},),)` |
| `!战吼` | `(({true, substring, "战吼"},),)` |
| `=火球术` | `(({false, exact, "火球术"},),)` |
| `!=火球术` | `(({true, exact, "火球术"},),)` |
| `/\$\\d+/` | `(({false, regex, "\$\\d+"},),)` |
| `!/\$\\d+/` | `(({true, regex, "\$\\d+"},),)` |
