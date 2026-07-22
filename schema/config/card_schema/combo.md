# card_schema 组合规则 — 讨论稿

> ⚠ 临时文件，组合规则定稿后删除。

## source / sources — 原子 vs 组装

字段按"是否需要跨 source 组装"分两类，用两个 key 区分：

| field type | key | 原因 |
|-----------|-----|------|
| `number` | `source` | 原子，无组装路径 |
| `enum` | `source` | 单选——同一时刻只存一个值，多 source 冲突无法裁决 |
| `string` | `source` | 原子，无组装路径 |
| `locale` | `source` | 原子，无组装路径 |
| `id` | `source` | 原子，无组装路径 |
| `boolean` | `sources` | 组装——OR of AND groups（外 OR 内 AND） |
| `enum_set` | `sources` | 组装——并集 |

`source`（单数）值是内联表，`sources`（复数）值是内联数组。二者互斥，同时存在报错。

`boolean` 和 `enum_set` 的 sources 数组结构不同：

- **`boolean`**：二维嵌套——外层 OR，内层 AND。每个内层数组是一个 AND group，group 之间任一命中即为 true
- **`enum_set`**：一维扁平——每个入口独立判定，通过者名字入 set，取并集

```toml
# 原子 — source 单数
[[fields]]
name = "费用"
type = "number"
source = { source = "tag", id = 48 }

# boolean — 二维嵌套，OR of AND groups
[[fields]]
name = "酒馆战棋可用"
type = "boolean"
sources = [
  [                                              # group 1: AND
    { source = "tag", id = 202, in = ["MINION"] },
    { source = "tag", id = 251 },
  ],
  [                                              # group 2: AND
    { source = "tag", id = 202, in = ["SPELL"] },
    { source = "tag", id = 223 },
  ],
]

# boolean — 单 group 退化为一个内层数组
[[fields]]
name = "可收藏"
type = "boolean"
sources = [
  [
    { source = "tag", id = 321 },
    { source = "tag", id = 2345 },
  ]
]

# enum_set — 一维扁平，各入口独立贡献入 set
[[fields]]
name = "聚类"
type = "enum_set"
sources = [
  { source = "tag", id = 423, name = "战吼关联" },    # 显式命名，覆盖 tags.423.name
  { source = "tag", id = 494 },                        # 未写 name，fallback 到 tags.494.name
]
```

## source type × field type 合并矩阵

sources 数组中的每个入口（`enum_set` 的扁平条目 / `boolean` 的 AND group 内条目），由 `source` 字段指定数据源、`id` 去对应源查类型，得到 registry type（number/boolean/enum/bitfield/string/locale/id）。registry type 和字段 `type` 一起决定合并语义。格子为空 = 无效组合，加载时报错。

### 数据源

| `source` | `id` | 如何得到 registry type |
|----------|------|----------------------|
| `"tag"` | tag ID（整数） | 查 tag_registry，取该 tag 的 type |
| `"card_data"` | 字段名（字符串） | 查 card_registry.toml，取该字段的 type。可能为 `string` / `locale` / `number` |
| `"set"` | —（无需） | 固定 `id` |

| source 　　 field → | `number` | `boolean` | `enum` | `enum_set` | `string` | `locale` | `id` |
|--------------|----------|-----------|--------|------------|----------|---------|------|
| **`number`** | direct | check | | | | | |
| **`boolean`** | | check | | fill | | | |
| **`enum`** | | check | direct | fill | | | |
| **`bitfield`** | | check | | fill | | | |
| **`string`** | | check | | | direct | | |
| **`locale`** | | | | | | direct | |
| **`id`** | | | | | | | direct |

### 语义

| 格子 | 行为 |
|------|------|
| **direct** | 值即字段值（仅 `source` 单数，不在此矩阵范围内） |
| **check** | 条件过滤。在 AND group 内全满足该 group 命中，group 间任一命中即 true。布尔值默认走 tag_registry 的 bool_kind，其他类型需运算符 |
| **fill** | 通过则名字入 set。各入口独立贡献，结果取并集。名字优先级：source 入口的 `name` > `tags.<id>.name`（fallback） |

### source 入口运算符

仅 `check` 和 `fill` 格需要。`direct` 格不适用——值本身就是字段值，无条件判断。

| source 类型 | 运算符 | 说明 |
|------------|--------|------|
| `boolean` | （无） | 默认走 tag_registry 的 `bool_kind` |
| `number` | `ge`, `le`, `in` | `ge`+`le` 同时写 = 区间（BETWEEN）。`in` = 多值 ANY |
| `enum` | `in` | `in` = 多值 ANY（单值写一个元素） |
| `bitfield` / `enum_set` | `in` | `in` = ANY（集合 ∩ 列表 ≠ ∅）。ALL 语义拆多个 AND 入口 |
| `string` | `in` | `in` = 多值 ANY（单值写一个元素） |

所有 source 入口可加 `not = true` 反转整个条件。`in`+`not` = NOT IN，`ge`+`le`+`not` = NOT BETWEEN。

`default` 仅 number → number direct 且 `source = "tag"` 时可用——tag 在本卡不存在时填入 `default` 值。不覆盖 guard 的 absent。

设计原则：独立于搜索查询语法，不使用 `value = "..."` 字符串 DSL。TOML key-value 静态可校验，加载即报错。

### 示例

```
number → number (direct)：    source = { source = "tag", id = 48, default = 0 }
number → boolean (check)：    { source = "tag", id = 1234, ge = 1 }
number → boolean (check)：    { source = "tag", id = 48, ge = 0, le = 5 }    -- 区间
boolean → boolean (check)：   { source = "tag", id = 321 }                   -- 默认 bool_kind
enum → boolean (check)：      { source = "tag", id = 202, in = ["MINION", "SPELL"] }
bitfield → boolean (check)：  { source = "tag", id = 476, in = ["MAGE"] }
string → boolean (check)：    { source = "card_data", id = "bgEvent", in = ["never"], not = true }
boolean → enum_set (fill)：   { source = "tag", id = 423 }                   -- 名字 → tags.423.name
enum → enum (direct)：        source = { source = "tag", id = 203 }
enum → enum_set (fill)：      { source = "tag", id = 200 }                   -- 名字 → metadata.<enum_ref>.values[v]
bitfield → enum_set (fill)：  { source = "tag", id = 476 }                   -- 拆 bit 灌名
string → string (direct)：    source = { source = "card_data", id = "artist_name" }
locale → locale (direct)：  source = { source = "card_data", id = "card_raw.name" }
id → id (direct)：            source = { source = "tag", id = 380 }
```

## 跨卡引用链穿透：`via`

每个 source entry（`sources` 内元素、`source` 单数）可声明 `via`，改变该 entry 的求值上下文：不在本卡上求值，而是沿引用链跳到目标卡，再在目标卡上求值。

`via` 参与计算，和 `not`、`in` 同级，都是 source entry 上的修饰符。

### 语法

```toml
# boolean — AND group 内各 entry 可独立声明 via
[[fields]]
name = "酒馆可选"
type = "boolean"
sources = [
  [
    { source = "tag", id = 251, via = [{ tag = 362, reverse = true }] },
  ]
]

# enum_set fill — flat entry
[[fields]]
name = "英雄职业"
type = "enum_set"
sources = [
  { source = "tag", id = 476, via = [{ tag = 362 }] },
]

# direct — source 单数
[[fields]]
name = "英雄技能描述"
type = "string"
source = { source = "card_data", id = "textInHand", via = [{ tag = 362 }] }
```

- `via` 是 source entry 上的可选修饰符，值为 hop 数组
- 每跳是一个 `{ tag, reverse? }` 对象：`tag` 指定引用 tag ID，`reverse = true` 反转该跳方向
- 正向跳：在上一跳目标卡上取 `tag` 的值，得到目标 card_id
- 反向跳：找到 tag 指向上一跳目标卡的那些卡
- 多级 hop 串联：每跳在上一跳的目标卡（集）上继续求值

### 行为约束

- 1:1 假设——任一跳解析出 0 或 >1，整条 via 链失败，该 source entry 不贡献值
- 失败不报错，静默丢弃
- via 只影响该 entry 的求值位置，不影响字段内其他 entry
- via 和 source type × field type 矩阵正交：跳转完成后，该 entry 的 source type 在目标卡上按原矩阵规则求值

## 字段适用性门禁：`guard`

`guard` 是一个字段级的 boolean 条件，决定该字段对当前卡**是否存在**。值结构复用 boolean `sources`（OR of AND groups），解析器无需两套逻辑。

```toml
[[fields]]
name = "酒馆可选"
type = "boolean"
guard = [
  [{ source = "tag", id = 362, via = [{ tag = 362, reverse = true }] }],
]
sources = [
  [{ source = "tag", id = 251, via = [{ tag = 362, reverse = true }] }],
]
```

- `guard` 未写 = 无门禁，字段始终适用
- guard 条目复用 source entry 全部修饰符：`source` / `id`、`in`、`not`、`via`
- guard 不满足 → 字段 absent（不是 false / 空集 / 空字符串），该卡没有这个属性
- guard 满足 → 照常走 `source` / `sources` / `special`

### 为什么是 absent 而非 false

搜索"酒馆可选 = 否"时：
- 伙伴卡，英雄 tag 251 不满足 → `false` ✓ 应出现在结果中
- 普通随从（guard 不满足）→ 字段 absent，不参与筛选

同为 false 的字段无法区分"不满足条件"和"没有这个属性"，absent 解决了过滤精度。

---

## 字段级 special

`special` 是 `source`/`sources` 之外的第三条路径——引擎全权负责值计算，人手不逐条定义。`special` 和 `source`/`sources` 互斥，适用于任意 field type。

| special 值 | field type | 行为 |
|-----------|-----------|------|
| `"keyword"` | `enum_set` | 扫 tag_registry 中所有 `keyword_name` 非空的 tag，灌名入 set |
| `"race"` | `enum_set` | 扫 tag_registry 中所有 `race_id` 非空的 tag + tag 200，灌名入 set |
| `"class"` | `enum_set` | CASE 分支：IF tag_476 > 0 THEN bitmask(476) ELSE tag_199 |
| `"standard"` | `boolean` | 根据系列轮换规则判定 |

合法 special 值由引擎硬编码。field type 列声明该 special 的产出类型，引擎在加载时校验，不匹配则报错。

```toml
[[fields]]
name = "关键字"
type = "enum_set"
special = "keyword"

[[fields]]
name = "标准模式可用"
type = "boolean"
special = "standard"
```

## 核心分歧点

1. ~~AND vs fill 由谁决定？~~ → **已解决**。由 source type × field type 矩阵行列交叉唯一确定，不需要手写 op。

2. ~~source 入口的比较运算符~~ → **已解决**。独立 TOML key-value 运算符（`ge`/`le`/`in`），加 `not = true` 覆盖所有否定。不耦合搜索查询语法。按 source 类型分配，见上方运算符表。

3. ~~CASE 分支~~ → **已解决**。`special = "class"`，字段级属性，引擎全权处理。

4. ~~动态 dispatch~~ → **已解决**。`special = "keyword"` / `special = "race"`，字段级属性，与 `sources` 互斥。

5. ~~命名一致性~~ → **已解决**。fill 入口可显式写 `name` 覆盖。未写时 fallback：bool → `tags.<id>.name`，enum → `metadata.<enum_ref>.values[origin_value]`，bitfield → `metadata.<bit_enum>.values[bit]`。tag_registry 的 name 退回装饰/参考值。

### 待决

（无）

### 延后

- **`source = "field"`**：source entry 引用另一个已计算字段的值（而非原始 tag/card_data），实现字段间依赖。判定复杂——涉及求值顺序、循环依赖检测，先搁置。
