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

`type` 是点分字符串，完整标识条件类型。sql_builder 按 `type` dispatch 到 handler。

```
Condition = FulltextCondition
          | TagNumberCondition | TagEnumCondition | TagBitfieldCondition | TagBooleanCondition
          | CardAssetNumberCondition | CardAssetStringCondition | CardAssetLocaleStringCondition
          | CompositeLabelCondition
          | SpecialClassesCondition | SpecialRaceCondition | SpecialKeywordsCondition
          | SpecialRefKeywordsCondition | SpecialSetCondition | SpecialStandardCondition
          | SpecialWildCondition | SpecialPlainTextCondition
```

### 共用字段

#### values

```
values: tuple[tuple[atom, ...], ...]
```

- 外层 tuple → `OR`（来自 `「」` 内空格拆分）
- 内层 tuple → `AND`（来自 `「」` 内 `&` 拆分）
- 单值和无 `「」` 场景保持此结构，一致性优先

#### resolve

任意 Condition 可附带 `resolve` 字段，从当前卡牌沿引用 tag 跳到目标卡后再应用 Condition。

```python
"resolve": list[{tag_id: int, direction: "forward" | "backward"}]
```

- `forward`：沿 tag 值指向的 dbf_id 跳转
- `backward`：查哪些卡的 tag 值指向当前卡
- 每个 `tag_id` 的 registry type 必须是 `card_id`
- 列表顺序 = 语法中的跳转链顺序（最左段边最贴近当前卡）

语法为复合左值（2026-08-25 收口，本意模型 + `^` 反向标记）：

```
[^]边->[^]边->…->字段:值
```

- 边只认 card_id 型 tag；`^` / `＾` 前缀 = 反跳（backward），缺省正跳
- 终端字段走完整 lookup 链（tag / card_asset / composite / special）
- 箭头右侧必须是 `字段:值` 形态——fulltext / 嵌套单元显式拒绝，
  链上违规（未知 tag、非 card_id 型边）同样显式拒绝并带原因上浮 warning

```
英雄技能->费用:>5
^英雄技能->费用:>5
→ {"type": "tag.number", "tag_id": 48, "values": …,
   "resolve": [{"tag_id": 1898, "direction": "forward" | "backward"}]}
```

历史记法与全部否决项（镜像箭头 `<-`、箭头右侧任意单元递归、装饰形
`@>`/`#>`、`被` 词法前缀等）见 decision
`implemented/feature/2026-08-25-hop-syntax-lhs-model.md`。

---

## type: "fulltext"

```python
{"type": "fulltext", "value": str}
```

无字段限定。跨名称（zhCN+enUS）、描述（plain_text zhCN+enUS）、GUID 搜索。纯数字 `value` 额外匹配 dbf_id。

---

## type: "tag.number" / "tag_raw.number"

面向 tag 的数值字段。`tag_raw.number` 跳过枚举翻译，始终数值比较。

```python
{"type": "tag.number", "tag_id": int,
 "values": tuple[tuple[NumberAtom, ...], ...]}
```

NumberAtom 内嵌 `negated`，每个 atom 独立控制取反。

## type: "tag.enum"

```python
{"type": "tag.enum", "tag_id": int,
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

## type: "tag.bitfield"

```python
{"type": "tag.bitfield", "tag_id": int,
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

## type: "tag.boolean"

```python
{"type": "tag.boolean", "tag_id": int, "value": bool}
```

---

## type: "card_asset.number"

直读 `card_asset_data` 数值列。

```python
{"type": "card_asset.number", "db_column": str,
 "values": tuple[tuple[NumberAtom, ...], ...]}
```

## type: "card_asset.string"

```python
{"type": "card_asset.string", "db_column": str,
 "values": tuple[tuple[StringAtom, ...], ...]}
```

## type: "card_asset.locale_string"

```python
{"type": "card_asset.locale_string", "db_column": str,
 "values": tuple[tuple[StringAtom, ...], ...], "locale": str | None}
```

`locale`：`None` = 跨 zhCN+enUS，否则单一 locale 名。

---

## type: "composite.label"

`composite_registry` 注册的字段。`composite` 字段名对应 `composites.toml` 中的 `fields[].label`。

```python
{"type": "composite.label", "composite": str,
 "values": tuple[tuple[LabelAtom, ...], ...],
 "sources": list[dict]}  # 来自 composite_registry，原样携带
```

---

## type: "special.*"

`special_field_registry` 注册的字段。每种 `field_key` 对应独立的 `type` 字符串。

### type: "special.classes"

```python
{"type": "special.classes",
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

### type: "special.race"

```python
{"type": "special.race",
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

### type: "special.keywords"

```python
{"type": "special.keywords",
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

### type: "special.ref_keywords"

```python
{"type": "special.ref_keywords",
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

### type: "special.set"

```python
{"type": "special.set",
 "values": tuple[tuple[LabelAtom, ...], ...]}
```

### type: "special.standard"

```python
{"type": "special.standard", "value": bool}
```

### type: "special.wild"

```python
{"type": "special.wild", "value": bool}
```

### type: "special.plain_text"

```python
{"type": "special.plain_text",
 "values": tuple[tuple[StringAtom, ...], ...], "locale": str | None}
```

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
| `「1\|2 >5」` | 两个 OR 分支（跨 group 展开）：`(({in, false, [1,2]},),)` ‖ `(({gt, false, 5},),)` |
| `「1\|2&<5」` | 同 group 两条 condition（AND）：`(({in, false, [1,2]},),)` + `(({lt, false, 5},),)` |

> scope 展开规则（2026-08-24 按实现勘正表示，语义不变）：`「」` 内**空格 =
> 跨 group OR**（每个子单元独立成组）；**`&` = 同 group 多条 condition**（每个
> 子单元独立成 condition，各 condition 的 values 恒为单 atom 组）。此前判例把
> `&` 写成单 condition 内层 atom 组——实现从不产出该形态。

### LabelAtom

```
LabelAtom = {"negated": bool, "labels": [str, ...]}
```

`|` 合并标签名到 `labels` 数组（语法糖，不产生 OR 分支）。`!` 作用在整个数组上（`negated: true`）。标签名→数值翻译由 SQL builder 完成。

`type`（enum/bitfield）由 `type` 字符串区分（`tag.enum` vs `tag.bitfield`），parser 不关心具体映射逻辑。

#### 示例

| 写法 | values |
|------|--------|
| `法师` | `(({false, ["法师"]},),)` |
| `!法师` | `(({true, ["法师"]},),)` |
| `法师\|牧师` | `(({false, ["法师","牧师"]},),)` |
| `!法师\|牧师` | `(({true, ["法师","牧师"]},),)` |
| `「！牧师 ！法师&！战士」` | 空格 OR 跨 group：`(({true, ["牧师"]},),)` ‖ 同 group 两条（AND）：`(({true, ["法师"]},),)` + `(({true, ["战士"]},),)` |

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
