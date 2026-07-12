# card_behavior — 各类型在搜索和展示层的行为

> ⚠ **临时讨论文档。** 此文件用于在 card_schema 格式设计期间集中讨论搜索层和展示层的需求。card_schema 格式确定后，搜索行为应迁入 `specs/web/search/spec.md`，展示行为应迁入对应的展示 spec。本文件届时删除。

## type → 搜索行为

| type | 值格式 | SQL 模式 |
|------|--------|---------|
| `number` | `n` / `>n` / `<n` / `>=n` / `<=n` / `n-m` / `n\|m` / `null` / `n?` | `= / > / < / >= / <= / BETWEEN / IN / NOT EXISTS / (= OR NOT EXISTS)` |
| `enum` | 标签名 或 `!标签名` | `= / !=` |
| `enum_set` | 标签名 | `IN` — 检测值是否在字段的值集合中 |
| `boolean` | `true` / `false` | `= 1 / = 0` |
| `string` | 子串 / `=精确` / `^前缀` / `/正则/` | `ILIKE / = / ILIKE prefix / ~` |
| `id` | `n` / `>n` 等 | 同 `number` |

## type → 展示行为

| type | 展示方式 |
|------|---------|
| `number` | 数字文本；缺失/不适用显示 `-` |
| `enum` | 中文标签文本 |
| `enum_set` | 标签组（chip list）；空集显示 `-` |
| `boolean` | —（通常不单独作为展示列） |
| `string` | 文本；locale 按用户语言选择 |
| `id` | 被引用对象的名称（card_id → 卡名；deck_id → 套牌名）；可点击跳转 |

## 待讨论

- `number` 缺失时的默认值由谁决定（card_schema 不承担，展示层按卡牌上下文判断？还是通过字段属性声明？）
- `enum_set` 的值集来源有三种（固定 metadata、动态扫描、手动枚举），source 如何区分
- `id` 类型是否应该在 card_schema 层声明展示穿透规则（如"card_id 显示为卡牌名称"）
