# compare — 版本对比页

`/web/compare/index.html` — 两个版本间的卡牌变更对比。给定 `from`（旧）和 `to`（新）两个版本，列出两者之间新增 / 移除 / 修改 / 不变的卡牌，支持瀑布流与表格双模式。

复用 cards 页的瀑布流组件、表格模式、搜索语法与列标题，差异只在"变更"这一个维度。

## 页面结构

```
┌─ topbar（sticky, 40px）─────────────────────────────────┐
│  炉石卡查                    版本对比    [状态]           │
├─ search-header（sticky, top: 40px）─────────────────────┤
│  ┌─ search-bar ───────────────────────────────────────┐ │
│  │  🔍  [input …………………………………………]  [搜索]           │ │
│  └────────────────────────────────────────────────────┘ │
│  ┌─ version-row ──────────────────────────────────────┐ │
│  │  [from 版本选择器]  →  [to 版本选择器]   [模式切换] │ │
│  └────────────────────────────────────────────────────┘ │
│  ┌─ chip-panel / order-panel ─────────────────────────┐ │
│  └────────────────────────────────────────────────────┘ │
├─ card-grid（瀑布流 或 表格，可滚动）────────────────────  │
└─────────────────────────────────────────────────────────┘
```

- 与 cards 页同构：topbar、搜索栏、chip 面板、排序面板、侧栏视图抽屉全部保留。topbar 视图标题带一级分类（`版本对比 / 酒馆战棋 / 时空扭曲`）。
- **URL `?view=` 恢复**（同 cards 页）：加载时读取 `?view=` 选中对应视图，未知 id
  兜底回"所有卡牌"；用户切换视图时 pushState 更新 URL（既有行为）。
- 多一行 **version-row**：`from` / `to` 两个版本选择器 + 模式切换按钮。
- 无侧栏视图时，`view` 为空（"所有卡牌"），增删退化为纯物理增删。

## 版本选择与顺序

- **`from < to` 强制**：`from` 永远比 `to` 旧（以 `version_id` 大小保证）。UI 上选择 `to` 后 `from` 只允许选 `version_id < to` 的版本；反过来选 `from` 后 `to` 只允许选更大的。
- **默认取最新两版**：进入页面时 `(from, to) = (上一版, 最新版)`，即 `version` 表按 `id DESC` 的前两个。
- 版本列表来自 `GET /api/versions`（按 `id DESC`，`versions[0]` 最新）。
- 库中少于 2 个版本时，显示"暂无上一版本可对比"，不发起查询。

## 变更分桶

每张卡在 `from` / `to` 两个版本下各有一个**视图可见性**布尔值，据此分四桶（2026-08-22 用户裁决「不变」应该显示，四桶构成 `s_from ∪ s_to` 的完全划分）：

| 桶 | 定义 | 说明 |
|----|------|------|
| `added`（新增） | `to` 可见、`from` 不可见 | 物理新增（`card_asset_data` 在 `to` 才有）+ 规则新增（两边都在但仅 `to` 满足视图） |
| `removed`（移除） | `from` 可见、`to` 不可见 | 物理移除（`to` 无数据）+ 规则移除（两边都在但仅 `from` 满足视图） |
| `modified`（修改） | 两边都可见，且四表任一变化 | tag / asset / text / set 任一维度有差异 |
| `unchanged`（不变） | 两边都可见，且四表均无变化 | `both \ modified`；多数桶（全库 35,000+ 张卡的绝大多数落此桶，v321→v322 无视图实测 35,411/35,713） |

- **可见性** = 卡在该版本 `card_asset_data` 中存在 **且** 满足视图 `groups/conditions`（若 `view` 为空，则可见性 = 物理存在）。
- **物理增删是规则增删的特例**：卡在一侧无数据时，该侧可见性恒为 false。故 `view` 为空时 `added/removed` 自动退化为纯物理增删。
- **`unchanged` 的判定口径是枚举层粗筛**（与 `modified` 同一口径）：粗筛无变化 ⇒ 精算层必无变化（asset 粗筛比全 14 locale ⊇ 精算的 zhCN，text/tag/set 两层语义一致）；反之仅非 zhCN locale 变化的卡被粗筛计入 `modified`（精算 diff 为空），不落 `unchanged`——沿用「粗筛宽松、精算精确」的既有差异（见数据方案节）。

### 「不变」是多数桶：分页与排序影响

- `total` 由三桶变更数（通常数百）变为四桶总数（全库量级，v321→v322 无视图实测 35,713），状态行文案为「N 张卡牌 · 增 X · 删 Y · 改 Z · 不变 W」。
- **瀑布流**：默认桶序下 `unchanged` 排最后，无限滚动需翻过数百张变更卡才到达（每页 50，v321→v322 需 ~7 页）；翻页仍按 50/页增量加载，无一次性渲染压力。
- **表格**：前端表格固定只取前 200 行（既有行为），默认桶序下 `unchanged` 在第 200 行之外不可见；指定 `order_by` 后四桶混排可见。要完整浏览 `unchanged` 需走瀑布流或带排序的表格。
- **sticky 表头**（同 cards 机制）：thead 恒 sticky，JS 动态设 `top = 40 + search-header 高度` 避开吸顶头部（渲染后 + resize 各设一次）。
- **排序**：`order_by` 作用于四桶合并集，`unchanged` 卡用 `to` 版本值参与排序（恒在 `p_to`，无回退分支）。

### diff 门槛：按物理存在统一

- **卡在 from/to 两边都物理存在** → 套精算层 diff（`modified` 全部、`added`/`removed` 中的规则增删）。
- **只有一侧物理存在** → 不 diff，只标 bucket（物理增删）。
- **`unchanged`** → 不 diff（枚举层粗筛已判四表无变化，粗筛无变化 ⇒ 精算无变化），`diff` 为 `null`。

## 模式规则

| 条件 | 瀑布流 | 表格 |
|------|--------|------|
| `(from, to) = (上一版, 最新版)` | 可用，并排显示新旧图 | 可用 |
| 其他（更早历史对比） | **禁用**，强制表格模式 | 可用 |

- 非最新两版时，模式切换按钮禁用；页面自动切到表格模式。
- 判断依据：`(from, to) == (versions[1].id, versions[0].id)`（`/api/versions` 按 `id DESC`）。
- 理由：瀑布流"并排新旧卡"依赖卡图两层快照（`current/` 最新全量 + `previous/` 上一版变更/删除卡旧图），更早历史无旧图。

## 排序

- 排序值来源：优先 `to` 版本值；`to` 无值（物理移除）回退 `from` 版本值。
- 默认排序（无 `order_by`）：bucket 顺序 `removed → added → modified → unchanged`，组内 `dbf_id` 升序。
- 指定 `order_by`：按指定字段排序；新增 / 修改 / 不变 / 规则移除用 `to` 值，物理移除回退 `from` 值。

## API

### 复用

| 端点 | 用途 |
|------|------|
| `GET /api/versions` | from/to 版本选择器（`{"versions": [{"id", "name"}], "total"}`） |
| `GET /api/views` | 侧栏视图导航树 |

### POST /api/cards/compare（新增）

对比查询。请求：

```json
{
  "from": 318,
  "to": 320,
  "view": "bg_minions",
  "or_groups": [["费用:>5"]],
  "order_by": [{"text": "dbf_id", "desc": false}],
  "offset": 0,
  "limit": 50,
  "format": "grid"
}
```

| 字段 | 语义 |
|------|------|
| `from` / `to` | 版本 id，`from < to`。必填 |
| `view` | 视图 id，决定可见性/分桶。缺省 = 无视图（纯物理增删） |
| `or_groups` | 搜索条件，**作用在 `to` 版本**，用于过滤变更集 |
| `order_by` | 排序，作用于变更集 |
| `offset` / `limit` | 分页（沿用搜索的 limit≤200 / offset≤10000 钳制） |
| `format` | `"grid"`（瀑布流，默认）或 `"table"` |

响应（`format="grid"`）：

```json
{
  "total": 35713,
  "buckets": {"added": 0, "removed": 0, "modified": 302, "unchanged": 35411},
  "cards": [
    {
      "dbf_id": 123,
      "bucket": "modified",
      "name": "火球术",
      "diff": {
        "tags":  [{"tag_id": 48, "name": "COST", "display_name": "费用", "type": "scalar", "old_value": 3, "new_value": 2, "old_label": null, "new_label": null}],
        "asset": [{"field": "m_name", "old_value": "旧名", "new_value": "新名", "diff_html": "..."}],
        "text":  [{"field": "html_text", "old_value": "...", "new_value": "...", "diff_html": "..."}],
        "set":   {"changed": true, "old_set_id": 3, "new_set_id": 5, "old_name": "经典", "new_name": "纳克萨玛斯"}
      }
    }
  ],
  "diagnostics": {}
}
```

- `cards` 是 `added / removed / modified / unchanged` 四集合合并后的分页结果，每张卡带 `bucket` 标记。
- 物理增删的卡 `diff` 为 `null`（无两版本可比）；`unchanged` 的卡 `diff` 为 `null`（枚举层已判无变化，跳过精算）。
- `buckets` 给出四桶各自总数（未过滤前的完整集统计）。

响应（`format="table"`）：

```json
{
  "total": 123,
  "table": {"columns": [...], "rows": [...]},
  "diagnostics": {}
}
```

- `columns` 沿用现有 `config/table_views/<table_config>.toml` 的列（列标题不变）；chip 列拆成 from/to 两个物理列，共享一个标题（`colspan=2`）。
- `rows` 每行是对应卡的 `to` 版本值；变化字段的单元格值替换为 diff 标记（见"列表模式 diff 呈现"）。行附 `dbf_id` 与 `bucket` 元字段（前端行点击用；列渲染由 `columns` 驱动，不消费它们）。

## 数据方案：枚举层 + 精算层

**备选战争（2026-08-19 定案，A 胜出）**：**B：管线预计算 diff 表**——只对
相邻版本成立；任意 from/to 需链式合并相邻 diff 会误报（A→B 改费用、
B→C 改回，链式并出 A→C 误报），全对预计算 O(320²) 不可行。
**C：读 card_snapshot**——撞备份表「仅恢复用途」禁令（见
schema/pg/card_snapshot.md）。**A：直查两分区 + 进程内结果集缓存**——
`version_id IN (from, to)` 恰是 LIST 分区裁剪最优姿势（只扫两分区），
选定后集合稳定、翻页复用，不改管线不加表。

### 枚举层（SQL 直查 + 进程内缓存）

一次算出四个 dbf_id 集合。同一 `(from, to, view)` 对只算一次，缓存结果集；翻页/切瀑布流表格都复用缓存。

```
输入: from_id, to_id, view_conditions（可为空）

1. 物理存在集合
   P_from = SELECT m_id FROM card_asset_data WHERE version_id = :from
   P_to   = SELECT m_id FROM card_asset_data WHERE version_id = :to

2. 视图可见集合（view_conditions 非空 → build_where(view_conditions, vid)；
   为空 → = 物理存在）
   S_from = SELECT cr.m_id FROM card_asset_data cr {joins} WHERE {where(:from)}
   S_to   = 同上（:to）

3. 分桶
   added     = S_to \ S_from
   removed   = S_from \ S_to
   both      = S_from ∩ S_to          # 修改候选
   modified  = 步骤 4 的变化并集
   unchanged = both \ modified

4. 修改判定（对 both，四表任一变化）
   tag 变化（比 origin_value，不算 is_power_keyword / is_reference）：
     SELECT DISTINCT t.dbf_id FROM card_tag t
     JOIN both b ON b.m_id = t.dbf_id
     WHERE t.version_id IN (:from, :to)
     GROUP BY t.dbf_id, t.tag_id
     HAVING COUNT(*) = 1 OR MIN(t.origin_value) IS DISTINCT FROM MAX(t.origin_value)

   set 变化：
     SELECT s.dbf_id FROM card_set s JOIN both b ON b.m_id = s.dbf_id
     WHERE s.version_id IN (:from, :to)
     GROUP BY s.dbf_id
     HAVING MIN(s.set_id) IS DISTINCT FROM MAX(s.set_id)

   text 变化（zhCN，四个 body 字段 + builder type）：
     SELECT t.dbf_id FROM card_text t JOIN both b ON b.m_id = t.dbf_id
     WHERE t.version_id IN (:from, :to)
     GROUP BY t.dbf_id
     HAVING MIN((t.raw_text ->> 'zhCN')) IS DISTINCT FROM MAX((t.raw_text ->> 'zhCN'))
         OR MIN((t.html_text ->> 'zhCN')) IS DISTINCT FROM MAX((t.html_text ->> 'zhCN'))
         OR MIN((t.plain_text ->> 'zhCN')) IS DISTINCT FROM MAX((t.plain_text ->> 'zhCN'))
         OR MIN((t.export_text ->> 'zhCN')) IS DISTINCT FROM MAX((t.export_text ->> 'zhCN'))
         OR MIN(t.text_builder_type) IS DISTINCT FROM MAX(t.text_builder_type)

   asset 变化（动态列，整行 JSONB 比较）：
     SELECT a.m_id FROM card_asset_data a JOIN both b ON b.m_id = a.m_id
     WHERE a.version_id IN (:from, :to)
     GROUP BY a.m_id
     HAVING COUNT(*) = 2
        AND MIN(to_jsonb(a) - 'version_id' - 'm_id')
            IS DISTINCT FROM MAX(to_jsonb(a) - 'version_id' - 'm_id')

   modified = tag变化 ∪ set变化 ∪ text变化 ∪ asset变化

5. 结果 = 四个有序 dbf_id 集合（unchanged = both \ modified，零额外查询）
```

**要点与边界**：

- 所有 `IN (:from, :to)` 查询被 LIST 分区裁剪到只扫两个分区，不碰其余版本。
- `tag` 的 `COUNT(*) = 1` 因已限定 `JOIN both`，只表示"该 tag 在一侧缺失"，不会与卡增删混淆。
- 所有值比较用 `IS DISTINCT FROM`，覆盖 NULL → 值 / 值 → NULL。
- `asset` 整行比较的 `to_jsonb` 对 `locale_text` 复合列的序列化需**实测验证**；它比全 14 locale，而精算层比 zhCN——粗筛宽松（宁可多报）、精算精确，差异可接受，在 spec 中明确此口径。
- 缓存 key = `(from_id, to_id, view_id)`，值 = 四集合 + 物理存在集合。进程内缓存，无显式失效（版本数据追加不改旧分区，同一 key 结果稳定）。

### 精算层（复用单卡历史 diff）

对当前页每张卡（50 张内），查 from/to 两版本四表数据，复用 `history.py` 的纯函数：

| 函数 | 用途 |
|------|------|
| `_diff_tags` | tag 差异（比 `origin_value`，附 label） |
| `_diff_asset` | asset 字段差异 |
| `_diff_text` | card_text 四字段 + builder type 差异 |
| `_diff_set` | set 归属差异 |
| `_enrich_text_diffs` / `_enrich_asset_diffs` | 生成 `diff_html`（字符级 diff） |

- 只有两边都物理存在的卡才走精算（`P_from ∩ P_to` 判断）；物理增删的卡 `diff = null`。
- 精算口径与单卡历史完全一致：tag 比 `origin_value`，不算 `is_power_keyword`/`is_reference`；asset/text 的 locale 取 zhCN。

## 列表模式 diff 呈现

变化单元格按列类型分三种呈现：

| 列类型 | 变化呈现 |
|--------|---------|
| 文本列（`name` / `guid` / `card_text` / `card_set`） | 字符级 `diff_html`（`diff_version_text`，HTML-aware 保留 `<b>/<i>`，复用 `diff_chip.css`） |
| 复合列（`stats`） | 旧 stats 文本 + 新 stats 文本并排 |
| chip 列（`card_type` / `rarity` / `class` / `race` / `spell_school`） | **拆 from/to 两列**（见下） |

**chip 列**：表头 `colspan=2` 共享标题；数据行三形态——**变化**拆左右两物理列（左 from 灰、右 to 正常），变化判定**先于套壳**：比 chip 前的原始值（`K_raw` 约定，见 table_views spec），不落在展示 HTML 上；**未变化/新增**合并单格（`colspan=2`）显 to chip；**移除/属性消失**合并单格显灰 from chip。chip 列的**纯值**变化（值非 HTML，如酒馆份数数字）由服务端包红/绿 diff chip 对、合并单格显示。未接线 `K_raw` 的视图回退 HTML 等值（builder 确定输出）。

**transform 列（`text_diff`，单列不拆）**：两源列（bg_minions / bg_buddies 的「描述」，源「卡牌描述」「金卡描述」）逐对做版本 diff 后分段拼：普卡段恒显示；「金卡」块仅当金卡描述**有版本故事**时另起（金卡描述版本间变化，或物理增删单侧按可见侧 cards 页折叠约定——可见侧金卡非空且 ≠ 该侧普卡）。金卡≠普卡但两边没变 → 折叠（金普静态差异是当前态信息非版本故事；v1 两侧并集方案实测 92-95% 行恒显金卡块，噪音被数据否决，lab 2026-08-25-compare-transform-desc）。

**动态回合列（bg_dark_gift，三态）**：build 返回 `(rows, extra_columns)`，compare 与 table_search 同款拆包，回合列取两侧 extras **并集**（turn_N 数字序、∞ 殿后）。每回合格 = 该回合"在圈"与否的版本 diff：**灰 = 退出圈（变短）、黄 = 保持、绿 = 新入圈（变长）**，两版都不在圈为暗点；∞ 列同规则。物理单侧零特例（from-only 整圈灰、to-only 整圈绿）。判定载体是 build 行附的 `turn_range` 元数据（min/max，None = 无限），不解析 HTML。刷出权重（4856）为独立数值列，走 stats 语义。

- 未变化的单元格显示 `to` 版本值，无 diff 标记。
- 前端渲染 `diff_html` 时不经过 `esc()`，直接 `innerHTML`（与单卡历史一致；`diff_version_text` 内部已对文本段 `_esc` 转义）。
- 物理增删的卡：只显示单侧值，不产生 diff 标记。

## 瀑布流呈现

复用 `CardGrid`，每格加 bucket 徽章；**展示形态是桶的纯函数**（2026-08-25 用户裁决，规则增删不再并排——并排语义回归"两边都可见且有变化"）：

| 桶 | 展示 |
|----|------|
| `added` | 单 `current` 图（物理/规则新增统一） |
| `removed` | 单 `previous` 图全灰（物理/规则移除统一） |
| `modified` | 并排 `previous/{dbf_id}.webp`（"旧"角标）+ `current/{dbf_id}.webp`，cell 级「新」徽章标新侧 |
| `unchanged` | 单 `current` 图（两边数据一致，`diff` 为 `null`） |

- **徽章**：`added`（绿）/ `removed`（红或灰，颜色沿用单卡 `.card-status` 体系）/ `modified`（橙）/ `unchanged`（蓝灰）；cell 级「新」徽章仅 `modified` 并排对有。
- **桶分隔横幅**（酒馆等级徽章风，2026-08-26）：每桶首卡渲染 `bucket-sep` ——圆形桶色徽章（桶名首字）+ 桶名 + `× 总数`（计数来自枚举层 `buckets`）+ 延伸细线；**本页首张也渲染**（首桶 prev 为 null，此前默认桶序下 `removed` 打头永无标题——bug 修复）。
- **removed 无旧图回退**：`previous/` 落图口径是管线侧数据变化判定（`detect_changes` + 物理删除，视图是 config 层概念管线不可见）——视图定义变化导致的规则移除卡无旧图。此时若精算 diff 四段全空（数据零变化 ⇒ 两图必然同渲染），回退 `current` 图灰度；diff 非空且无旧图（枚举与管线口径错位：set 变化 / builder type 变化 / `export_text` 未变的 text 变化）落文字占位。
- **规则增删的改面信息**：规则增删可与数据变化共存（bucket 由可见性定，不由变/不变定），此类卡的改面不在瀑布流展示，由表格模式 `diff_html` 与单卡详情承载。
- **变体**：恒请求无后缀主图 `{dbf_id}.webp`（cards 页的 `_hero`/`_bgs` 变体找图未在 compare 实现；modified 并排遇变体翻转时旧侧仍是主图，已知缺口）。
- **点击交互（与 cards 页同构）**：左键 = 页内 `CardDrawer` 抽屉快览——`removed` 桶传 `from` 版本（物理移除卡在 `to` 版本无数据，抽屉会空），其余桶传 `to` 版本；右键 = 新标签页开 `/web/detail/index.html?dbf={dbf_id}` 完整详情（不带版本）。表格行同构（行点击按行附 `bucket` 元字段决定抽屉版本）。
- 更早历史对比无旧图，瀑布流已禁用（见"模式规则"）。

## 文件清单

| 文件 | 角色 |
|------|------|
| `src/web/compare/index.html` | 页面结构 + CSS/JS 引用 |
| `src/web/compare/app.js` | from/to 选择 + 分桶 + 模式切换 + 瀑布流并排 + 表格 diff |
| `src/web/compare/style.css` | 对比页专属样式（version-row、并排格、徽章） |
| `src/server/api/compare/api.py` | `POST /api/cards/compare` 端点（枚举 + 缓存 + 分页） |
| `src/server/api/compare/enumerate.py` | 枚举层：四集合 SQL + 缓存 |
| `src/server/api/compare/diff_page.py` | 精算层：当前页复用 history diff 纯函数 |
| 复用 | `card_grid.js` / `table.js` / `diff_chip.css` / `escape.js` / `card_drawer.js` |

## 验收标准

1. 默认进入对比页，`(from, to)` 自动取最新两版，瀑布流可用，`modified` 的卡并排新旧图。
2. 切换到更早的 from/to 时，模式按钮禁用、自动进入表格模式；表格列出变化字段的 `diff_html`（旧→新高亮）。
3. `view` 为空时，`added/removed` 只含物理增删；选 `bg_minions` 等视图时，规则增删（tag 翻转进出视图）也计入对应桶。
4. `from > to` 的非法输入被拒绝（422）。
5. 搜索语法（`费用:>5` 等）只作用在 `to` 版本；物理移除的卡（`to` 无数据）在有搜索条件时被过滤。
6. 物理增删的卡 `diff = null`，不套精算；规则增删与修改的卡有完整四维度 diff；`unchanged` 的卡 `diff = null` 且默认排序下排最后（第四桶分隔条「不变」）。
7. 枚举结果按 `(from, to, view)` 缓存：同参数翻页不重复执行全量 SQL。
8. 库中少于 2 个版本时显示"暂无上一版本可对比"。
