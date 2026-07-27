# CardRecord — 卡牌上下文（中间层）

`CardRecord(dbf_id, version_id)` 是卡牌详情页的数据中间层。所有卡牌详情 API 的数据都从这里获取，不直接查 PG。

## 设计原则

1. **按需加载** — `@cached_property`，首次访问才触发 PG 查询
2. **缓存结果** — 同一实例内幂等，多次访问不重复查询
3. **生命周期 = 一次请求** — API handler 创建实例，用完即弃，GC 回收
4. **单一数据源** — API handler 只做 HTTP 层的事（参数解析、响应格式化），数据全部从 CardRecord 拿

## API

```python
ctx = CardRecord(dbf_id, version_id)
ctx.raw_tags          # {tag_id: origin_value}
ctx.asset             # card_asset_data 全列（dict）
ctx.card_text         # card_text 行（dict | None）
ctx.set_info          # set_registry 行（dict | None）
ctx.version_name      # str
ctx.first_seen_version  # str
ctx.images            # {"normal": bool, "hero": bool, "bgs": bool}
ctx.guid              # str（m_noteminiguid，非 locale）
ctx.name              # {locale: str}（m_name，locale_text 全量）
ctx.set_id            # int | None
ctx.counterparts        # list[int] — 等效卡牌 dbf_id 列表
ctx.related             # list[int] — 关联（衍生/召唤/变形）dbf_id 列表
```

## 派生属性（读 raw_tags + 配置，不单独查表）

```python
ctx.stats             # list[dict]  — 属性 stat 列表（含条件过滤）
ctx.identity          # list[dict]  — 身份 chip 列表
ctx.tags              # list[dict]  — 所有 tag，含 label 富化
ctx.status            # str         — "new" | "changed" | "unchanged"
ctx.diff_tags         # list[dict]  — 版本间变化的 tag（仅 status=changed 时非空）
```

## 数据来源

### raw_tags — `card_tag` 表

```sql
SELECT tag_id, origin_value, is_power_keyword, is_reference
FROM card_tag
WHERE dbf_id = %s AND version_id = %s
```

返回 `{tag_id: (origin_value, is_power_keyword, is_reference)}`，三字段全量保存。

### asset — `card_asset_data` 表

```sql
SELECT * FROM card_asset_data
WHERE m_id = %s AND version_id = %s
```

返回 `card_asset_data` 全列，locale_text 列保留完整 `{locale: text}` 结构，不提取单一语言。列名按 `card_asset_registry.toml` 的 `order` 排序，`order` 缺失的字段排最后。列类型从 `card_asset_registry.toml` 读取，用于区分 locale_string / string / number。

### card_text — `card_text` 表

```sql
SELECT * FROM card_text
WHERE dbf_id = %s AND version_id = %s
```

`raw_text` / `html_text` / `export_text` / `plain_text` 均保留完整 `{locale: text}`。`text_builder_name` 通过 `get_builder_type_names()` 解析。

### set_info — `set_registry` 表 + `tag_enum` join

```sql
SELECT sr.*, te.label AS name
FROM set_registry sr
LEFT JOIN tag_enum te ON te.value = sr.set_id
  AND te.enum_class = 'TAG_CARD_SET'
  AND te.variant = 's_cardSetNames'
WHERE sr.set_id = %s
```

`name` 保留完整 `{locale: text}`。其余列为 `set_registry` 原生字段。
```

### version_name — `version` 表

```sql
SELECT version_name FROM version WHERE id = %s
```

### first_seen_version — `card_asset_data` + `version` 联表

```sql
SELECT v.version_name FROM card_asset_data ca
JOIN version v ON v.id = ca.version_id
WHERE ca.m_id = %s ORDER BY ca.version_id ASC LIMIT 1
```

### images — 文件系统

检查 `artifacts/card_images/current/` 下三个 variant 是否存在：

```
{dbf_id}.webp       → normal
{dbf_id}_hero.webp  → hero
{dbf_id}_bgs.webp   → bgs
```

返回 `{"normal": bool, "hero": bool, "bgs": bool}`。

### guid / name / set_id

从 `asset` 中提取：`asset["m_noteminiguid"]`、`asset["m_name"]`、`asset["set_id"]`（set_id 单独存为属性方便 set_info 使用）。

## 派生属性：stats

逐个 tag 按规则生成 stat 条目，包含条件过滤（如英雄才显示护甲、随从才显示攻击力）。

| 属性 | tag_id | 显示条件 |
|------|--------|---------|
| 费用 | 48 | 非 BG 随从 |
| 攻击力 | 47 | 卡牌类型为武器/随从/佣兵 或 value > 0 |
| 生命值 | 45 | 卡牌类型为英雄/随从/武器/地标/佣兵 或 value > 0 |
| 耐久度 | 54 | 卡牌类型为武器 或 value > 0 |
| 护甲 | 292 | 卡牌类型为英雄 或 value > 0 |
| 鲜血符文 | 2196 | value > 0 |
| 冰霜符文 | 2197 | value > 0 |
| 邪恶符文 | 2198 | value > 0 |
| 酒馆等级 | 1440 | value > 0 |
| BG 低甲 | 2954 | value > 0 |
| BG 双打甲 | 3206 | value > 0 |

每个条目结构：`{label: str, value: int}`。

## 派生属性：identity

逐个 tag 按规则生成身份 chip。

| 身份 | tag_id | 输出 |
|------|--------|------|
| 职业 | 199 + 476 | `[{category: "职业", label: "法师"}]`（多职业展开为多项） |
| 类型 | 202 | `{category: "类型", label: "随从"}` |
| 稀有度 | 203 | `{category: "稀有度", label: "传说"}` |
| 种族 | 200 + 2522~2588 | 列表，主种族 + 第二种族（从 tag name 提取种族名） |
| 法术派系 | 1635 | `{category: "法术派系", label: "火焰"}` |

## 派生属性：tags

`raw_tags` 每条 → `{id, value, type, name, display_name, enum_ref, bit_enum, value_label}`。`value_label` 按 type 解析：

- `enum` → `tag_enum` 查 label
- `bitfield` → 拆位，逐个 `tag_enum` 查 label
- 其他 → `None`

## 派生属性：status / diff_tags

查上一个版本（`version_id - 1` 或 `ORDER BY id DESC LIMIT 2` 拿前两个），比较 tag 值：

- 不存在上一版本 → `"new"`
- 上一版本没这张卡 → `"new"`
- tag 值完全相同 → `"unchanged"`
- 有差异 → `"changed"`，同时生成 `diff_tags`（每条含 `id, name, old, new, old_label, new_label`）

## 标签解析器（label resolver）

`stats` / `identity` / `tags` 三个派生属性都需要把 tag 值翻译成标签。需要一个统一的 label 解析层。

### 输入

- `tag_id` → 从 `tag_registry` 获取 type / enum_ref / bit_enum
- `value` → 从 `raw_tags` 获取

### 输出

- enum：单个 label 或 `None`
- bitfield：`[{label, bit}]` 列表

### 缓存策略

同一 variant（如 `s_classNames`）可能在多个 tag 上被引用。variant 级别的 `tag_enum` 查询结果应缓存，避免重复查 PG。

## label 查询批量化

`tags` 派生需要为 ALL tags 做 label 富化。不是逐个 `SELECT ... FROM tag_enum WHERE variant = %s`，而是——首次访问时收集所有涉及的 variant → 一条 `WHERE variant = ANY(%s)` 批量查回 → 按 variant 分拆缓存。后续不再触发 PG 查询。

## card_type_id / is_bg_minion

保存 `raw_tags[202]` 作为 `card_type_id`。`is_bg_minion` = `card_type_id == MINION && (raw_tags[1440] > 0 || set_id == BG_SET_ID)`。这两个无标签翻译需求，存原始值。

## 配置依赖

| 文件 | 用途 | 访问方式 |
|------|------|---------|
| `tag_registry.toml` | tag 元数据（type/enum_ref/name） | `tag_registry` 单例 |
| `card_asset_registry.toml` | asset 列顺序 + 类型 | `card_asset_registry` 单例 |
| `composites.toml` | 多职业等组合字段 | `composite_registry` 单例 |

## 与 TomlStore 的关系

`CardRecord` 不继承 `TomlStore`——它不是配置文件读写，是数据库查询封装。它读取 `tag_registry` / `card_asset_registry` / `composite_registry` 单例，但不写入。

### counterparts — `card_counterpart` 表

牌库等效关系（不同版本的"同一张牌"），双向。当前卡无论是 src 还是 tgt 都纳入。

```sql
SELECT tgt_dbf_id FROM card_counterpart WHERE src_dbf_id = %s
UNION
SELECT src_dbf_id FROM card_counterpart WHERE tgt_dbf_id = %s
```

### related — `card_related` 表

衍生/召唤/变形关系，有向。两个方向语义不同但统一返回 dbf_id 列表。

```sql
SELECT tgt_dbf_id FROM card_related WHERE src_dbf_id = %s
UNION
SELECT src_dbf_id FROM card_related WHERE tgt_dbf_id = %s
```

## 不在 CardRecord 范围内的

- `tag_registry.toml` 编辑 → 由 tag editor API 负责
- `card_asset_registry.toml` 编辑 → 由 card asset editor API 负责
- 卡牌图片生成 / 重渲染 → 由 `queue-regen` endpoint 负责，`has_image` 只读状态
- 卡牌间关联查询 → 不属于"单卡上下文"
