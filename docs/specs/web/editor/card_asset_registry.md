# card_asset_registry — 编辑器

列表页，显示 CARD asset 所有字段（~30 条），编辑器管理 `name` / `aliases` / `description` 三个文本字段，其余列为流水线写入只读展示。

## 页面状态

单视图，无需详情页。

```
列表视图（全量 ~30 条，无需分页）
  │
  │ 搜索 / 排序
  │
  └── inline 编辑 · 失焦自动保存
```

URL：`/editor/cards`，无 hash 路由。

## 表格

### 列

| 列 | 可排序 | 宽 | 编辑 | 说明 |
|----|--------|-----|------|------|
| order | ✓ | 50px | — | 字段排序权重，从 0 开始自增。流水线写入 |
| field_name | ✓ | 140px | — | CARD asset 原始字段名，等宽字体。流水线写入 |
| type | ✓ | 90px | — | 数据类型（`number` / `string` / `locale_string`）。流水线写入 |
| name | ✓ | 120px | 文本 | 中文显示名。空字符串 = 不暴露。人编辑 |
| aliases | ✓ | auto | chip 列表 | 搜索别名，每个别名一个 chip。人编辑 |
| description | ✓ | auto | 文本 | 字段含义描述，可空。人编辑 |

默认按 `order` 升序。点击列头切换排序（升/降序互切），当前排序列头高亮。

### 文本编辑交互

`name` 和 `description` 为 inline 文本输入框。点击单元格聚焦编辑，`input` 事件标记脏（dirty），失焦（`blur`）时自动保存。保存行为见下方"自动保存"节。

### Chip 编辑交互

`aliases` 列为 chip 列表 + 尾部文本输入框。每个 chip 右侧有 × 按钮，点击删除该 chip 并触发保存。尾部输入框：按 Enter 或失焦时将文本转为新 chip 并触发保存。

## 搜索

页面上方单一搜索框，匹配 `field_name` 和 `name`。包含即命中，不区分大小写。右侧显示匹配数 `/` 总数。

搜索框随输入实时过滤（无防抖）。修改搜索条件时，先保存所有脏字段再执行过滤。

## 自动保存

没有保存按钮。每个字段编辑后失焦时独立保存。

| 状态 | 指示 | 触发 |
|------|------|------|
| 已保存 | 正常外观 | 初始态 / 保存完成后 |
| 保存中 | 无显式指示（~30 行保存极快） | 失焦后 |
| 保存失败 | 控制台 console.error | PATCH 返回非 2xx |

规则：
- 失焦 → 若该字段脏 → 发起 PATCH → 成功回正常 / 失败 console.error
- 别名增删 chip → 立即标记脏 + 立即发起保存
- 排序 / 搜索前 → `flushDirty()` 遍历所有脏字段顺序保存完再渲染
- 离开页面前无需额外处理——每次失焦独立保存，没有待保存队列

## API

### `GET /api/card-asset-registry`

无查询参数。全量返回 ~30 条。

返回：

```json
{
  "metadata": {
    "version": "36.0.0.246003",
    "core_hash": "41b34d7c"
  },
  "fields": [
    {
      "field_name": "m_ID",
      "order": 0,
      "type": "number",
      "name": "数据库 ID",
      "aliases": ["dbf_id", "card_id"],
      "description": "游戏内部的唯一标识"
    }
  ],
  "total": 28
}
```

字段按 `order` 升序排列。`field_name` 为 CARD asset 原始字段名，`name` 为人编辑的中文显示名（空字符串 = UI 不暴露该字段）。

### `PATCH /api/card-asset-registry/{field_name}`

请求体：仅需修改的字段，全部三个键都写。

```json
{
  "name": "数据库 ID",
  "aliases": ["dbf_id", "card_id"],
  "description": "游戏内部的唯一标识"
}
```

验证规则：
- `name` 若提供，必须为 string
- `aliases` 若提供，必须为 string 数组
- `description` 若提供，必须为 string
- 不提供则不变

写入方式：原子写入当前 `card_asset_registry.toml`——先写 `.tmp`，`os.replace()` 替换。只修改目标 `[fields.<field_name>]` 下的三个字段，不触碰其他字段、其他节和 metadata。

成功返回 200：

```json
{
  "ok": true,
  "field_name": "m_ID"
}
```

field_name 不存在 → 404。

## 读写边界

| 列 | 写入者 |
|----|--------|
| `name` | **编辑器（本页）** |
| `aliases` | **编辑器（本页）** |
| `description` | **编辑器（本页）** |
| `order` | **流水线** — 编辑器只读展示 |
| `field_name` | **流水线** — 编辑器只读展示 |
| `type` | **流水线** — 编辑器只读展示 |
| `metadata` | **流水线** — 编辑器不触碰 |
