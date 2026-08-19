# set_registry — 编辑器

列表页，显示所有系列（~200 条），编辑器管理 `is_wild` / `is_standard` 两个 toggle，其余列为流水线写入只读展示。

## 页面状态

单视图，无需详情页。

```
列表视图（全量 200 条，无需分页）
  │
  │ toggle / 过滤 / 搜索
  │
  └── inline 编辑 · 自动保存
```

URL：`/web/editors/sets.html`，无 hash 路由。

## 表格

### 列

| 列 | 可排序 | 宽 | 编辑 | 说明 |
|----|--------|-----|------|------|
| ID | ✓ | 60px | — | 系列 ID，等宽字体 |
| 名称 | ✓ | auto | — | 来自 `tag_enum`（`s_cardSetNames`），只读 |
| 枚举 | ✓ | 140px | — | C# 枚举名，等宽字体。空则留空 |
| 狂野 | ✓ | 80px | toggle | 狂野模式，点击切换 |
| 标准 | ✓ | 80px | toggle | 标准模式，点击切换 |
| 卡牌数 | ✓ | 80px | — | 当前版本该系列的卡牌张数 |

默认按 `id` 升序。点击列头切换排序（升/降序互切），当前排序列头高亮。

### Toggle 交互

`is_wild` / `is_standard` 列表内 inline 切换，点击即生效。自动保存行为见下方"自动保存"节。

切换时短暂显示 spinner（200ms 最小展示），保存成功后消失。

## 搜索栏

| 筛选 | 类型 | 默认 | 说明 |
|------|------|------|------|
| 搜索 | 文本输入 | 空 | 匹配系列名、enum_name。包含即命中，不区分大小写 |

即时触发过滤，无防抖。

## 自动保存

没有保存按钮。每个 toggle 切换后独立保存。

| 状态 | 指示 | 触发 |
|------|------|------|
| 已保存 | 正常 toggle 外观 | 初始态 / 保存完成后 |
| 保存中 | toggle 灰色 + 微 spinner | 点击后 |
| 保存失败 | toggle 红色边框 + tooltip "保存失败，点击重试" | PATCH 返回非 2xx |

规则：
- 点击 toggle → 立即发起 PATCH → toggle 进入保存中状态 → 成功回正常 / 失败标红
- 连续快速切换同一个 toggle：每次切换都发起保存，不排队（仅保留最后一次）
- 离开页面前无需额外处理——每次切换独立保存，没有待保存队列

## API

### `GET /api/sets`

查询参数：

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `search` | string | 空 | 匹配系列名、enum_name |
| `sort` | string | `id` | 排序字段 |
| `order` | string | `asc` | asc / desc |

返回：

```json
{
  "sets": [
    {
      "id": 1952,
      "name": "安戈洛龟途",
      "enum_name": "THE_LOST_CITY",
      "is_wild": true,
      "is_standard": true,
      "card_count": 42
    }
  ],
  "total": 197
}
```

`name` 来自 `tag_enum`（`TAG_CARD_SET` / `s_cardSetNames`）。全量返回不分页（200 条以内）。

### `PATCH /api/sets/{set_id}`

请求体：仅需修改的字段。

```json
{
  "is_wild": true
}
```

验证规则：
- `is_wild` 若提供，必须为 boolean
- `is_standard` 若提供，必须为 boolean
- 不提供则不变

写入方式：调用 `set_registry` 单例的 `set_wild()` / `set_standard()`。

成功返回 200：

```json
{"ok": true}
```

404 仅在提供了合法 bool 值且 set 不存在时返回。

## 读写边界

| 列 | 写入者 |
|----|--------|
| `is_wild` | **编辑器（本页）** |
| `is_standard` | **编辑器（本页）** |
| `card_count` | **API 实时计算** — 只读展示 |
| 其余全部列 | **流水线** — 编辑器只读展示 |
