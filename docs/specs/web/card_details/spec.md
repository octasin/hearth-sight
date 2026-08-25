# CardRecord — 卡牌上下文（中间层）

`CardRecord(dbf_id, version_id)` 是卡牌详情页的数据中间层。所有卡牌详情 API 的数据都从这里获取，不直接查 PG。

## 设计原则

1. **按需加载** — `@cached_property`，首次访问才触发 PG 查询
2. **缓存结果** — 同一实例内幂等，多次访问不重复查询
3. **生命周期 = 一次请求** — API handler 创建实例，用完即弃，GC 回收
4. **单一数据源** — API handler 只做 HTTP 层的事（参数解析、响应格式化），数据全部从 CardRecord 拿

**性能预期注（2026-07-28 实测定标，用户定性 2026-08-22）**：温热请求中
DB 查询 ~5ms、FastAPI 框架层 ~65ms——框架开销是无感地板，不值得优化；
DB 才是可感知轴（500ms 级用户就有感觉），优化火力只投 DB。计时代码
（_timings）属临时需求，测完即删不留生产。

## 模块分层（2026-07-28 定案）

**CardRecord 是对 card 的聚合壳**（用户定性 2026-08-22）：四张源表数据
聚合成一个对象 + 解析访问器——"有什么"归 record，"怎么摆"归 display。

| 层 | 目录 | 模块 | 职责 |
|----|------|------|------|
| 抽象解析（跟着 record） | `record/` | card.py / composite.py / special.py | 按规则/代码从 raw_tags 拼出字段值 |
| 展示业务（跟着 API） | `display/` | stats.py / identity.py / card_info.py / bg_races.py | label、颜色、条件过滤 |

- record/ 三文件而非 mixin 四拆：composite/special 是 CardRecord 的紧耦合
  访问器，放一起（mixin 方案被否决，用户原话"我的意思就是 record,
  special, composite 三个文件"）；`card.py` 避名 `record.record`，
  `__init__.py` 仅 re-export
- 三层字段体系：简单字段 = tag_registry 直读；复合字段 = composites.toml
  sources 规则 → `@resolver`（与 locale_text 复合类型无关，见 glossary
  消歧）；特殊字段 = special_fields.toml 声明 label/type/aliases + 逻辑在
  special.py 各自实现
- **identity 后端全权控制**：前端不感知 category——顺序、颜色由
  identity.py `CATEGORY_COLORS` 单方面决定，前端按 API 返回顺序渲染
  （前端 IDENTITY_ORDER 与 CSS 类规则已删）；新增 identity 类别前端零改动

## API

### 主端点

```python
ctx = CardRecord(dbf_id, version_id)
```

| 端点 | 用途 |
|------|------|
| `GET /api/cards/{dbf_id}` | 单卡全数据（最新版本）— 含 asset/data/text/set/tags/stats/identity/diff_tags。`?version_id=X` 查指定旧版本；未指定时自动回退到该卡最后存在的版本 |
| `GET /api/cards/{dbf_id}/diff?from=X&to=Y` | `CardDiff` — 任意两版本的 tag/asset/text/set 全量对比 |
| `GET /api/cards/{dbf_id}/versions` | 该卡存在的所有版本列表 |
| `GET /api/cards/{dbf_id}/history` | `build_history()` — 全量版本历史，仅含相邻版本对中有变化的条目 |
| `POST /api/cards/{dbf_id}/queue-regen` | 加入卡图修复队列（需 API Key） |

### CardRecord 属性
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
```

## 数据来源

### raw_tags — `card_tag` 表

```sql
SELECT tag_id, origin_value, is_power_keyword, is_reference
FROM card_tag
WHERE dbf_id = %s AND version_id = %s
```

返回 `{tag_id: TagValue(origin_value, is_power_keyword, is_reference)}`，`TagValue` 是三字段 namedtuple，全量保存。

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

`raw_text` / `html_text` / `export_text` / `plain_text` 均保留完整 `{locale: text}`。`text_builder_name` 通过 `get_builder_type_names()` 解析。`api.py` 最终只返回 `zhCN` 单字符串。

### set_info — `set_registry` 表 + `tag_enum` join

```sql
SELECT sr.*, te.label AS name
FROM set_registry sr
LEFT JOIN tag_enum te ON te.value = sr.set_id
  AND te.enum_class = 'TAG_CARD_SET'
  AND te.variant = 's_cardSetNames'
WHERE sr.set_id = %s
```

`name` 保留完整 `{locale: text}`。`api.py` 最终只返回 `zhCN` 单字符串。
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

## status / diff_tags（API handler 内计算）

`status` 和 `diff_tags` 不在 `CardRecord` 上，由 `api.py` 的 handler 在请求内计算。逻辑：

查最新两个版本（`ORDER BY id DESC LIMIT 2`），比较 tag 值：

- 只有一个版本或上一版本没这张卡 → `"new"`
- tag 值完全相同 → `"unchanged"`
- 有差异 → `"changed"`，同时生成 `diff_tags`（每条含 `id, name, old, new`，enum/bitfield 类型的 tag 额外带 `old_label, new_label`）

## 版本对比端点

### GET /api/cards/{dbf_id}/diff

对比指定卡牌在两个版本间的差异。`from` 为旧版本（baseline），`to` 为新版本（target）。响应中 `old_value` / `old_label` 来自 `from`，`new_value` / `new_label` 来自 `to`。

由 `CardDiff`（`diff.py`）实现，比较四个维度：

| section | 比较内容 | 输出 |
|---------|---------|------|
| `tags` | `card_tag` 全量 tag，union 两个版本的所有 tag_id | 每条含 `tag_id, name, display_name, type, changed, old_value, new_value, old_label, new_label` |
| `asset` | `card_asset_data` 全量字段 | 每条含 `field, changed, old_value, new_value`。`locale_text` 字段比较指定 locale（默认 `zhCN`） |
| `text` | `card_text` 的 `raw_text/html_text/plain_text/export_text` + `text_builder_type` | 每条含 `field, locale, changed, old_value, new_value`。`text_builder_type` 附带 `old_label/new_label`（builder type 名称） |
| `set` | `card_set` 的 `set_id` | `changed, old_set_id, new_set_id, old_name, new_name` |

`has_changes` 为四者 `changed` 的 OR。未变化的条目仍返回但标记 `changed: false`。

**diff_html 富化（2026-08-25 起）**：响应组装时对 `text` / `asset` 条目跑
`_enrich_text_diffs` / `_enrich_asset_diffs`（与 history 端点、compare 表格同源），
变化条目附字符级 `diff_html`，前端直接 `innerHTML`。CardDiff 的 sections 是
property（每次访问重算），handler 捕获一次再 enrich/返回。

### GET /api/cards/{dbf_id}/versions

列出该卡存在的所有版本（`card_asset_data JOIN version`），按 `version.id DESC`。

### GET /api/cards/{dbf_id}/history

全量版本历史——该卡所有相邻版本对中有变化的差异。由 `build_history()`（`history.py`）实现。

**数据源**：`card_tag` / `card_asset_data` / `card_text` / `card_set` 四张表，每条表一次查询拉全版本数据。不走 `card_snapshot`。

**处理流程**：
1. 查版本列表（`card_asset_data JOIN version WHERE m_id = %s`）
2. 串行查询四张表，按 `version_id` 分组
3. Python 侧对相邻 `version_id` 逐对比较
4. 完全无变化的版本对从 `history` 数组中去除
5. tags / asset / text 只返回有变化的条目；set 只在变化时返回

**性能特征**：温缓存 ~380ms，与卡牌版本数无关（瓶颈是 PG 分区总数，不是该卡的版本数）。locale_text 复合类型通过 `register_composite` 在 Python 侧提取 `zhCN`，避免 SQL 侧 `(column)."zhCN"` 的昂贵解构。

**响应结构**：
```json
{
  "dbf_id": 123,
  "versions": [
    {"version_id": 1, "version_name": "30.0.0"},
    {"version_id": 2, "version_name": "30.2.0"}
  ],
  "history": [
    {
      "from": {"version_id": 1, "version_name": "30.0.0"},
      "to":   {"version_id": 2, "version_name": "30.2.0"},
      "tags":  [{"tag_id": 48, "name": "COST", "display_name": "费用", "type": "scalar", "changed": true, "old_value": 3, "new_value": 2, "old_label": null, "new_label": null}],
      "asset": [{"field": "m_name", "changed": true, "old_value": "旧名", "new_value": "新名", "diff_html": "<span class=\"diff-chip\">..."}],
      "text":  [{"field": "html_text", "changed": true, "old_value": "旧文本", "new_value": "新文本", "diff_html": "<span class=\"diff-chip\">..."}],
      "set":   {"changed": true, "old_set_id": 3, "new_set_id": 5, "old_name": "经典", "new_name": "纳克萨玛斯"}
    }
  ]
}
```

**字符级 diff**（`text_diff.py` → `diff_version_text()`）：
- **text 字段**：`html_text` / `raw_text` / `plain_text` / `export_text` 的变更经过字符级 `SequenceMatcher` diff
- **asset 字段**：`string` / `locale_string` 类型的字段（如 `m_name`）经过字符级 diff；`m_noteminiguid` 跳过，仅显示原始值对比
- `number` 类型字段不生成 `diff_html`，仅返回 `old_value` / `new_value`
- 输出合并后的 HTML 字符串存入 `diff_html` 字段，保留 new 版本的 `<b>/<i>` 标签
- 差异段用 `<span class="diff-chip"><span class="diff-chip-item diff-old">旧</span><span class="diff-chip-item diff-new">新</span></span>` 标记
- 前端渲染 `diff_html` 时不经过 `esc()`，直接 `innerHTML`
- 与金卡文本 diff（`diff_html_text`）共享底层 diff 引擎（`_strip_tags` / `_build_segments` / `_merge_short_gaps`），使用独立的 CSS class（`diff-old` / `diff-new` vs `diff-normal` / `diff-golden`）

**前端交互**：
- 版本历史以紧凑统一表格展示，列：`版本 | 来源 | 字段 | 值比较`
- 版本列通过 rowspan 合并同版本对的行，block 间用分隔线区分
- 变更条目分两类：**Base**（Card Asset: `m_noteminiguid` / `m_name`；Set: `set id`；Card Text: `m_cardtextbuildertype` / `raw_text` / `html_text`）和 **Tag**（所有 tag 变更）
- 切换到「版本差异」或「版本历史」tab 时左侧卡图面板自动隐藏，表格撑满全宽
- 无折叠交互，所有变更直接可见
- **「版本差异」tab 同款表格**（2026-08-25 用户裁决"diff = 任意版本对的 history 格式"）：
  列 `来源 | 字段 | 值比较`（版本对在表格上方头部条显示，来自选择器）；只渲染
  changed 行（扁平化复用 `_flattenHistoryEntry`），未变化条目收进可展开折叠条；
  text/asset 变化行内联 `diff_html`。旧四手风琴（Tags/Asset/Text/Set）与
  `diff-entry-*` / `diff-stats-*` 样式族已随之移除

### 纯函数 vs 集成测试

| 函数 | 测试位置 | 类型 |
|------|---------|------|
| `_diff_tags` / `_diff_asset` / `_diff_text` / `_diff_set` | `test_history.py` | 纯函数（无 PG 依赖） |
| `_enrich_text_diffs` / `_enrich_asset_diffs` | `test_history.py` | 纯函数 |
| `diff_version_text` / `_version_diff_chip` | `test_text_diff.py` | 纯函数 |
| `build_history` | `test_history.py` | mock cursor 集成测试 |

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
