# tag_registry — 编辑器

## 页面状态

```
列表视图 ←────────────────→ 详情视图
  │                            │
  │ 点击行                      │ ← 返回列表
  │                            │
  └────────────────────────────┘
```

URL 使用 hash 路由：`/editor/tags#/`（列表）、`/editor/tags#/48`（tag 48 详情）。

浏览器前进/后退正常工作。

## 列表视图

### 筛选栏

| 筛选 | 类型 | 默认 | 说明 |
|------|------|------|------|
| 搜索 | 文本输入 | 空 | 匹配 ID、name、game_tag_name。包含即命中，不区分大小写 |
| status | 多选 chip | 全选 | new / pending / done / review / retired |
| type | 多选 chip | 全选 | unknown / scalar / bool / enum / bitfield / card_id / deck_id / subset_id / tag_id / entity_id |

搜索框 300ms 防抖触发查询。chip 点击即时触发。

### 表格

列顺序和内容：

| 列 | 可排序 | 宽 | 说明 |
|----|--------|-----|------|
| ID | ✓ | 64px | tag ID，等宽字体 |
| status | ✓ | 80px | 色点 + 文字，不换行 |
| type | ✓ | 80px | 当前标注类型，不换行 |
| game_tag | ✓ | 200px | C# 枚举名，等宽字体，溢出省略号 |
| name | ✓ | auto | 人标注的显示名，空则留空 |
| 卡牌数 | ✓ | 64px | card_count，右对齐等宽 |

默认按 ID 升序。点击列头切换排序（升/降序互切）。当前排序列头高亮。

### 无限滚动

每页 50 条，滚到底自动加载下一页。底部显示"共 N 条 · 已加载 M 条 · 滚动加载更多"。

### 行交互

| 操作 | 行为 |
|------|------|
| 左键 | 当前页面跳转到详情 `#/id` |
| 右键 | 新窗口打开 `/editor/tags#/id` |

## 详情视图

### 布局

左侧固定宽度编辑面板 + 右侧 tab 区域。

```
┌──────────────┬──────────────────────────────────────┐
│ 编辑面板      │ 参考文章 │ 代码参考 │ 卡牌分布          │
│              │                                      │
│ name [____]  │  (tab 内容)                           │
│ aliases[+..] │                                      │
│ type [enum▾] │                                      │
│ [type-extra] │                                      │
│ desc [____]  │                                      │
│              │                                      │
│ ○ 已保存     │                                      │
└──────────────┴──────────────────────────────────────┘
```

### 编辑面板字段

| 字段 | 控件 | 说明 |
|------|------|------|
| name | text input | 显示名。空则回退 game_tag_name |
| aliases | chip 输入 | 输入框 + 回车 → 生成 chip。点击 × 移除。元素间无优先级，set 语义 |
| type | dropdown | 10 个 type 值 |
| type-extra | 原位替换 | 见下方类型联动 |
| description | textarea | tag 含义描述 |

### 类型联动（type-extra 槽位）

一个固定槽位，切 type 时内容和标签原位替换。不显示时 `visibility: hidden` 占位——表单高度不跳。

| type | 槽位标签 | 控件 | 选项 |
|------|---------|------|------|
| enum | enum_ref | dropdown | metadata 中的所有 enum key |
| bitfield | bit_enum | dropdown | metadata 中的 bitfield-compatible key |
| bool | bool_kind | dropdown | undecided / eq1 / ge1 |
| 其他 | — | 隐藏 | — |

### 自动保存

没有保存按钮。编辑区底部状态指示器：

| 状态 | 指示 | 触发 |
|------|------|------|
| 已保存 | 绿点 + "已保存" | 初始态 / 保存完成后 |
| 未保存 | 橙点 + "未保存" | 字段变更后 |
| 保存中 | 灰点闪烁 + "保存中..." | debounce 触发后 |

规则：
- 字段变更 → 标记未保存 → 2 秒无操作 → 自动保存
- 点"返回列表" → 如果有未保存内容，立即保存再跳转
- 关闭标签页 → beforeunload 兜底保存

### Tab 1：参考文章

**数据源**：`knowledge/notes/tags/by_id/tag{id}_{NAME}.md` 或 `{id}.md`（fallback）。

未找到文件时显示"暂无参考文章"。

客户端 markdown 渲染支持的语法：h1-h4、段落、粗体 (`**`)、行内代码、围栏代码块、表格、块引用、无序列表、水平线。

### Tab 2：代码参考

**数据源**：`artifacts/tag_code_refs.toml`（由 `pipeline/tag_code_refs/` 生成），按需从 `artifacts/full_cs/` 读取实际代码。

展示命中代码片段：`文件名 · 方法名:行号` 作为 title，代码块中匹配行高亮。代码块使用等宽字体 + 暗色背景 + `white-space: pre` 保留缩进，每行独立 `<span>` block 元素。高亮行用金色半透明背景 + 金色文字。

### Tab 3：卡牌分布

#### 默认行为

全部卡片瀑布流，dbf_id 升序，50 张/批，无限滚动。CSS Grid 5 列布局（`repeat(5, 1fr)`），gap 6px。

#### 版本筛选

版本筛选框位于值筛选下方，默认使用最新版本。输入框支持前缀匹配自动补全：输入版本号前缀（如 `36.0`），下拉显示匹配的版本列表，上下键导航，Tab/Enter 选中。选中后显示完整版本号，右侧 × 按钮可清除选中回到最新版本。

版本列表来自 `GET /api/versions`（全局 320 个版本，id 降序），在卡牌分布 tab 首次加载时拉取一次，切换 tag 不重新请求。

#### 卡片渲染

每个卡片单元格由 `.card-cell-image`（卡图容器）组成。卡图使用 `border-radius: var(--radius-card)` 圆角裁剪。

**有卡图**：渲染 `<img>` 元素，卡图底部透明区叠加 `tag_value` 显示（绝对定位 `bottom: 4%`）。

**无卡图**（`has_image: false`）：渲染 `.no-img` 占位框（保持 512:707 比例，同真卡布局空间）。占位框内部分三层：
- 顶部：`#dbf_id · guid`（mono 小字）
- 中部：卡名（粗体正文字号）
- 下方：卡牌效果文本（plain_text，flex spacer 居中在下半区）
- 底部：value 显示（与有卡图同位置 `bottom: 4%`）

占位框用 `position: absolute; top: 11%; left: 11%; right: 14%; bottom: 13%` 缩进匹配卡图可视区。

**value 显示**：格式由 API 返回的 `value_display` 字段计算。enum 类型 → `LABEL [N]`，bitfield 类型 → `LABEL1 [1]  LABEL2 [4]`，其他类型 → `[ N ]`。type/enum_ref 变更后通过 `GET /api/tags/{id}/value-labels` 获取新标签映射，前端 `refreshCardValues()` 原地更新文本，不重新拉取卡片数据。

#### 值筛选

输入框，支持搜索语法子集：

| 语法 | 示例 | 含义 |
|------|------|------|
| 单值 | `4` | value = 4 |
| 多值 | `1\|3\|4` | value IN (1,3,4) |
| 范围 | `>=3` `<=7` `3-7` | value >= 3, value <= 7, value BETWEEN 3 AND 7 |
| 组合 | `>=3 & <=7` | AND 连接多个条件 |

输入时下拉提示：前缀匹配实际存在的值 + 枚举标签（如有）+ 卡数。键盘上下选择，回车确认。按 `|` `&` 切分 token，对最后一个 token 做前缀匹配。

解析复用 `src/server/search/parser.py:parse_number_value()`。

#### 卡片交互

| 操作 | 行为 |
|------|------|
| 左键卡片 | 新页面打开 card_detail（独立页面模式） |
| 右键卡片 | 右侧 Drawer 滑入 card_detail |

### Tab 4：版本趋势

ECharts 折线图，横轴为版本（时间序），纵轴为卡牌数量。选型（2026-07-25
lab 三库实测，用户选定）：Lightweight Charts x 轴强制时间类型被排除；取
ECharts 的底部 dataZoom 滑块 + 内置 legend + 富 tooltip。四条线对应 `tag_stats` 表的四个统计量：

| 系列 | 说明 | Y 轴 |
|------|------|------|
| 总数 | `card_count` — 总出现次数（含 0） | 左 |
| 非零 | `non_zero_count` — origin_value != 0 | 左 |
| =1 | `eq1_count` — origin_value = 1（bool 判定：eq1 = non_zero → bool） | 左 |
| distinct | `distinct_count` — 不同值的个数（2 → bool，10 → enum，100+ → scalar） | 右 |

交互：legend 点击切换系列显示、滚轮缩放、拖拽平移、底部滑块（dataZoom）、悬停 tooltip 显示版本名 + 四条线的值。

数据源：`GET /api/tags/{id}/version-counts`，从 `tag_stats` 表读取（管线增量预计算）。

## API

### `GET /api/tags`

查询参数：

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `search` | string | 空 | 匹配 ID/name/game_tag_name |
| `status` | string | 空 | 逗号分隔的状态值。空 = 全选 |
| `type` | string | 空 | 逗号分隔的类型值。空 = 全选 |
| `sort` | string | `id` | 排序字段 |
| `order` | string | `asc` | asc / desc |
| `page` | int | 1 | 页码 |
| `per_page` | int | 50 | 每页条数 |

返回：

```json
{
  "tags": [
    {
      "id": 48,
      "game_tag_name": "COST",
      "name": "法力值消耗",
      "type": "scalar",
      "status": "done",
      "card_count": 35314
    }
  ],
  "total": 9500,
  "page": 1,
  "per_page": 50
}
```

### `GET /api/tags/{id}`

返回单个 tag 完整数据，包含所有人工字段和自动字段。见 `specs/schema/config/tag_registry.md` 字段定义。

### `PATCH /api/tags/{id}`

请求体：仅需修改的人工字段。未提供的字段保持不变。

```json
{
  "name": "法力值消耗",
  "type": "scalar",
  "description": "卡牌的法力值消耗"
}
```

验证规则：
- `type` 必须在 type 枚举内
- type=enum 时 `enum_ref` 必填，且必须在 metadata 中存在
- type=bitfield 时 `bit_enum` 必填，且必须在 metadata 中存在
- type=bool 时 `bool_kind` 必填
- type 切换为不需要 ref/bool_kind 的类型时，清除对应的旧值

写入方式：原子写入 `config/tag_registry.toml`（先 `.tmp`，`os.replace()`）。

### `GET /api/tags/{id}/reference`

返回 `knowledge/notes/tags/by_id/` 下的参考文章 markdown。匹配规则：正则 `^tag(\d+)(?:_|\.)` 匹配 `tag017_PLAYSTATE.md`、`tag008.md` 等格式，或直接匹配 `{id}.md`。文件不存在 → 404。

### `GET /api/tags/{id}/code-refs`

读取 `artifacts/tag_code_refs.toml`，按 tag ID 取 sections。每节包含 `file` + `lines`（命中行数组）+ `snippet_start` / `snippet_end` + `title`。按需从 `artifacts/full_cs/<file>` 读取实际代码内容。

返回：

```json
{
  "sections": [
    {
      "file": "EntityBase.cs",
      "lines": [1023],
      "snippet_start": 1018,
      "snippet_end": 1030,
      "code": "...",
      "title": "EntityBase.cs · GetClasses:1020"
    }
  ]
}
```

### `GET /api/versions`

返回所有已知的游戏版本，id 降序排列。

```json
{
  "versions": [
    {"id": 320, "name": "36.0.3.247416.246003"},
    {"id": 319, "name": "36.0.0.246003"}
  ],
  "total": 320
}
```

### `GET /api/tags/{id}/version-counts`

返回该 tag 在每个游戏版本的四个统计量（总数、非零、=1、distinct），供版本趋势图使用。数据来自 `tag_stats` 预计算表。

```json
{
  "tag_id": 48,
  "points": [
    {"version": "1.0.0.3140", "card_count": 450, "non_zero_count": 450, "eq1_count": 101, "distinct_count": 12},
    {"version": "36.0.3.247416.246003", "card_count": 19030, "non_zero_count": 18821, "eq1_count": 2948, "distinct_count": 24}
  ]
}
```

### `GET /api/tags/{id}/value-labels`

轻量端点，仅返回当前 tag 类型的枚举标签映射（供前端 type/enum_ref 变更后重算 value 显示，不重新拉卡片数据）。

返回：

```json
{
  "tag_type": "enum",
  "labels": {"1": "DEATHKNIGHT", "2": "DRUID", ...}
}
```

### `GET /api/tags/{id}/cards`

查询参数：

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `value_filter` | string | 空 | 值筛选表达式（`4`、`1\|3\|4`、`>=3 & <=7`）。后端用 `parse_number_value()` 解析 |
| `version_id` | int | 空 | 指定游戏版本 ID。不传 = 最新版本 |
| `offset` | int | 0 | 偏移 |
| `limit` | int | 50 | 每批数量 |

返回：

```json
{
  "cards": [
    {
      "dbf_id": 48198,
      "name": "露娜的口袋银河",
      "guid": "ULD_156",
      "text": "在本回合中，你的所有随从的法力值消耗为（1）点。",
      "value": 7,
      "value_display": "MAGE [7]",
      "has_image": true
    }
  ],
  "total": 29884,
  "value_distribution": {"12": 14621, "2": 1703},
  "value_labels": {"1": "DEATHKNIGHT", "2": "DRUID"}
}
```

`value_distribution` 是所有值的卡数分布。`value_labels` 是枚举标签映射（用于值筛选下拉提示和初始渲染）。`value_display` 已格式化为最终显示字符串。`has_image` 由服务端检查 `artifacts/card_images/current/{dbf_id}.webp` 文件是否存在。
