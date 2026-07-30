# special_fields.toml — 文件格式

## 定位

特殊处理字段的元信息注册表——这些字段需要单独代码处理，不同于 tag 直读 / asset 直读 / composite 规则。搜索层和详情面板据此获知字段的存在、显示名、类型、别名。

**不包含**：简单字段（应用层硬编码）、复合字段（在 `composites.toml`）。

## 文件结构

```toml
[fields.classes]
label = "职业"
type = "enum_set"
aliases = ["职业", "class", "classes"]
enum_ref = "s_classNames"   # 可选，仅 enum / enum_set 时
```

`[fields.<col_name>]` section，`col_name` 与 composites.toml 中的 special 值一致。

## 字段属性

| 属性 | 必须 | 类型 | 说明 |
|------|------|------|------|
| `label` | 是 | string | 中文显示名 |
| `type` | 是 | string | 数据类型，见 type 枚举 |
| `aliases` | 否 | list\<string\> | 搜索别名（应含中文名） |
| `enum_ref` | 否 | string | 枚举 variant 名。仅 `type="enum"` / `type="enum_set"` 时可用 |

## type 枚举

`number` / `boolean` / `enum` / `enum_set` / `id_set` / `label_set` / `string` / `locale` / `id`

## 校验规则

- `label` 不为空
- `type` 在 type 枚举内
- `enum_ref` 若提供，必须在 tag_registry metadata 中存在
- col_name 必须对应一个有效的 special 值（见 specials.md）

## 与其它文件的关系

| 文件 | 关系 |
|------|------|
| `composites.toml` | 复合字段定义，互不重叠 |
| `tag_registry.toml` | `enum_ref` 引用 metadata 中的 s_* variant |
| PG `tag_enum` | 消费端按 `enum_ref` 查翻译 |
| PG `keyword_text` / `card_race` | `id_set` 字段的翻译表 |
