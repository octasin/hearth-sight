# card_schema 组合规则 — 讨论稿

> ⚠ 临时文件，组合规则定稿后删除。

## 需覆盖的场景

### 1. 单 source — 平凡

type 映射后值即字段值。无组合。

```toml
[[fields]]
name = "费用"
type = "number"
[[fields.source]]
tag = 48
```

### 2. 多 source AND → boolean

全通过才为 true。source 入口可能是 tag(scalar)、tag(bool)、card(number) 等，需要比较运算符。

```toml
[[fields]]
name = "酒馆战棋可用"
type = "boolean"
[[fields.source]]
card_data = "bgEvent"
ne = "never"
[[fields.source]]
tag = 1234
ge = 1
```

**待讨论**：
- 比较运算符有哪些（eq / ne / gt / ge / lt / le）？
- boolean 类型的 source 入口需要运算符吗（默认 value ≥ 1），还是隐式？

### 3. 多 source fill → enum_set

每个 source 入口独立贡献名字入 set。

```toml
[[fields]]
name = "聚类"
type = "enum_set"
[[fields.source]]
tag = 423   # bool → tag.name 入 set（如果 value ≥ 1）
[[fields.source]]
tag = 494
```

**待讨论**：
- boolean 类型入口在 enum_set 上下文中，名字来源是 `tags.<id>.name`？
- enum 类型入口的名字来源是 `metadata.<enum_ref>.values[tag_value]`？
- bitfield 类型入口，每个 set bit 的名字来源同上？
- 空 set 怎么处理（展示 `-`？null?）

### 4. 条件分支 CASE → enum_set

一个 source 的值决定用哪条分支。

```toml
[[fields]]
name = "职业"
type = "enum_set"
# 待定
```

**待讨论**：
- 分支条件怎么表达（IF tag_476 > 0 THEN bitmask(476) ELSE tag_199）？
- 这是 source 层面的 CASE，还是单独的 subtype dispatcher？

### 5. 动态值集 dispatch → enum_set

值集来源不是 TAG，而是扫描 tag_registry 的规则。

```toml
[[fields]]
name = "关键字"
type = "enum_set"
# 待定 — 扫所有 keyword_name 非空的 tag

[[fields]]
name = "种族"
type = "enum_set"
# 待定 — 扫所有 race_id 非空的 tag + tag 200
```

**待讨论**：
- dispatch 关键="keyword" / "race" 是写在 source 层级还是字段层级？
- 动态扫描出的 tag 集，和手动写的 tag ID，在同一个 source 里可以混编吗？

## 核心分歧点

1. **AND vs fill 由谁决定？** — 字段 type（boolean=AND, enum_set=fill）隐式决定？还是 source 入口显式声明 op？

2. **source 入口的比较运算符** — 仅 boolean AND 场景需要，还是所有场景都需要？

3. **CASE 分支** — 怎么写，是否进 source 体系？

4. **动态 dispatch** — keyword / race 的特殊处理怎么写进 source？

5. **命名一致性** — boolean entry 在 enum_set 中产出的名字来自哪？enum entry 的名字来自哪？
