# editor — 编辑器总览

三个独立编辑页面，共用 topbar 导航 + tokens.css。各自独立开发，交互模式不同。

## 路由与导航

| 路由 | 页面 | 说明 |
|------|------|------|
| `/editor/tags` | tag_registry 编辑器 | ~9,500 条，重筛选 + 类型联动表单 |
| `/editor/sets` | set_registry 编辑器 | ~200 条，toggle + 文本 |
| `/editor/cards` | card_asset_registry 编辑器 | ~30 条，简单表格 |

三个页面是独立 HTML 文件，不是 SPA。共享资源：`src/web/shared/tokens.css`、card_grid 模块、card_detail 组件。

### Tag 间跳转

编辑器内部 tag A → tag B 的跳转：打开新页面，不记录来路。每个页面独立存在，谁打开的谁不重要。没有面包屑栈。

### Card 详情触发

card_detail 组件容器无关，两种触发方式：

| 触发 | 行为 | 实现 |
|------|------|------|
| 左键卡片 | 在新独立页面打开 card_detail | `GET /cards/{dbf_id}` 全页渲染 |
| 右键卡片 | 右侧 Drawer 滑入 card_detail | 同一份组件，drawer 容器渲染 |

hover 卡片 → popover 预览（属于 card_grid 的交互，见 `card_grid.html`）。

## 数据读写规则

编辑器只修改人工字段。自动字段（管道生成）只读展示。

### 写入方式

原子写入：先写 `.tmp`，`os.replace()` 替换。只修改当前 tag 条目，不触碰其他 tag 和 metadata。

## 共享 API

### 搜索语法复用

tag 编辑器卡牌分布的值筛选复用 `parse_number_value()`（`src/server/search/parser.py:419`）。该函数无依赖，纯字符串 → 运算符+值列表。支持：单值 `4`、多值 `1|3|4`、范围 `>=3` `<=7` `3-7`、null。

### API 端点汇总

| 方法 | 路由 | 用途 | 消费者 |
|------|------|------|--------|
| GET | `/api/tags` | tag 列表（分页、筛选、排序） | tag_registry 列表 |
| GET | `/api/tags/{id}` | 单个 tag 完整数据 | tag_registry 详情 |
| PATCH | `/api/tags/{id}` | 更新人工字段，原子写回 TOML | tag_registry 编辑 |
| GET | `/api/tags/{id}/reference` | knowledge notes markdown 原文 | 参考文章 tab |
| GET | `/api/tags/{id}/code-refs` | full_cs 搜索 `GAME_TAG.{name}` 命中片段 | 代码参考 tab |
| GET | `/api/tags/{id}/cards` | 卡牌分布，含值筛选 | 卡牌分布 tab |
| GET | `/api/cards/{dbf_id}` | 单卡完整数据 | card_detail 组件 |

## 展示三要素与组件复用

- **卡牌展示三要素**：任何卡牌展示必须含 卡牌名 + dbf_id + guid
  （卡图下方 `.card-id` 行，等宽字体 muted 色 `#48198 · ULD_156`）
- **card_detail 双模式**：同一组件（`window.CardDetail.render`）两份
  容器——独立页面（居中 900px）+ Drawer（右侧 700px，Esc 关闭），
  编辑器与 card browser 共享
- **tag 行点击**跳转对应 tag 编辑页（新窗口，不记来路）

## 实现约束

- **静态资源一律本地 vendor**（`/web/vendor/`，如 echarts.min.js）——
  大陆环境外部 CDN 不可达或极慢（判例 2026-07-26：Google Fonts +
  jsDelivr 致页面 20 秒白屏）

- 前端：vanilla JS + CSS，不引入 Vue/React/Tailwind/npm build
- 视觉：全部使用 `src/web/shared/tokens.css` 变量，禁止硬编码色值
- card_detail 和 card_grid 作为可复用模块提取到 `src/web/`
- 编辑器 spec 只定义 API 契约、状态机、信息架构；不定义字号/颜色/间距
