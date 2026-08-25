# cards — 卡牌浏览器

`/web/cards/index.html` — 卡牌搜索与浏览主页面。

## 页面结构

```
┌─ topbar（sticky, 40px）─────────────────────────────────┐
│  炉石卡查                    卡牌浏览器    [搜索状态]     │
├─ search-header（sticky, top: 40px）─────────────────────┤
│  ┌─ search-bar ───────────────────────────────────────┐ │
│  │  🔍  [input …………………………………………]  [搜索]           │ │
│  └────────────────────────────────────────────────────┘ │
│  ┌─ chip-panel ───────────────────────────────────────┐ │
│  │  ① [费用:>5] & [类型:法术]  +                       │ │
│  │  ② [火球]  +                                        │ │
│  └────────────────────────────────────────────────────┘ │
├─ card-grid（瀑布流，可滚动）────────────────────────────  │
│  ┌──┐ ┌──┐ ┌──┐ ┌──┐ ┌──┐                              │
│  │  │ │  │ │  │ │  │ │  │                              │
│  └──┘ └──┘ └──┘ └──┘ └──┘                              │
│  ┌──┐ ┌──┐ ┌──┐ ┌──┐ ┌──┐                              │
│  …                                                      │
└─────────────────────────────────────────────────────────┘
```

- **topbar**: 40px sticky。☰ 按钮在左端，品牌名 + `/` + 当前视图标题（**带一级分类**：`卡牌浏览器 / 酒馆战棋 / 时空扭曲`，2026-08-25）。无视图时标题为"卡牌浏览器"
- **search-header**: sticky `top: 40px`。搜索栏始终可见——无论是否选中视图
- **card-grid**: CSS Grid `repeat(auto-fill, minmax(180px, 1fr))`

## 侧栏抽屉

点击 topbar 的 ☰ 按钮 → 左侧滑出抽屉（240px 宽），显示视图导航树。点击遮罩层或选中视图后关闭。

视图树来自 `config/card_views.toml`，通过 `GET /api/views` 加载。两级结构：一级分类标题（不可点击），二级视图项（点击选中高亮、关闭抽屉、发起查询）。

## 视图模式

选中视图后，视图的 conditions 成为**背景筛选条件**，与搜索栏输入 AND 合并：

- 搜索栏始终可用——在视图背景下进一步筛选
- `POST /api/cards/search` 同时发送 `view` 和 `or_groups`，后端将 view 条件复写到每个搜索 OR 组
- URL 参数：`?view=bg_minions` 直达某视图，前进/后退切换
- 若视图 `groups = []`（如"所有卡牌"），等同于无背景筛选

### 设计不变式（2026-08-01 定案；search_like 理由为用户 2026-08-22 一手）

- **单选跳转**：同一时间只有一个视图生效——多选叠加（checkbox 模式）
  不做（用户一手：不希望模式太复杂，单选简单且符合需求——酒馆随从与
  法术这类分开做视图即可，无多选必要）；进一步过滤由搜索栏与视图背景
  的 AND 合并承接
- **search_like 是编写态脚手架，非持久字段**：人直接写语法树 TOML 易错
  （AI 写更容易写错），故用搜索语法字符串编写 →
  `run/generate_card_views.py` 复用 search parser 编译为语法树写入同一
  文件 → **删除 search_like**。服务器加载只认语法树，**永不解析
  search_like**——加载器零解析面
- **为什么必须删**：search_like 的左值是标记名（tag/字段名，来自**可变的
  标注层**）——字符串持久化即与可变标记死耦合；语法树在生成时已解析为
  稳定标识（tag_id 等），是去耦合终态。终态文件零 search_like 残留

## 搜索栏

- 输入即解析：`input` 事件触发前端切割（只切 `&` 和空格，保护 `""` 和 `「」` 内部）
- Enter 或点击"搜索"按钮 → `POST /api/cards/search` 调用 CardGrid 瀑布流
- `?q=...` URL 参数可预设初始查询

## Chip 面板

- **OR 组**（空格分隔）：每个组一行，组内 AND 连接（`&` 分隔）
- 点击 chip 切换禁用态（半透明）→ 搜索时忽略禁用的条件
- `×` 按钮删除单个条件，`+` 按钮在行尾追加新条件
- 后端语义警告（rejected conditions）以红色标注显示在面板底部

## CardGrid 瀑布流

- 组件：`src/web/shared/card_grid.js` — `CardGrid.render(container, opts)`
- 50 张/页，滚动触底自动加载下一页
- 每格渲染：`<img src="/images/current/{dbf_id}.webp">`

### 卡牌交互

| 操作 | 行为 |
|------|------|
| **左键点击** | 打开 CardDetail 抽屉（右侧滑出，width: `min(1050px, 95vw)`） |
| **右键点击** | 新标签页打开 `/web/detail/index.html?dbf=X` |

## CardDetail 抽屉

左键点击卡片时，调用 `CardDetail.render(container, dbfId)` 在抽屉内渲染完整卡牌详情组件。

### 布局

- 抽屉面板宽 `min(1050px, 95vw)`，右滑出，高度铺满视口
- CardDetail 组件内部：左侧 300px 卡图区 + 右侧 flex:1 tab 区
- 隐藏组件自身的 subheader（`.drawer .card-subheader { display: none }`）和 border/shadow（抽屉面板提供视觉边界）
- 关闭方式：点击遮罩层 / 点击 × 按钮

### 与独立详情页的关系

CardDetail 组件（`src/web/detail/component.js`）支持两种渲染上下文：

| 上下文 | 入口 | 关闭 | subheader |
|--------|------|------|-----------|
| 独立页面 | `/web/detail/index.html?dbf=X` | 浏览器后退 | 显示 |
| 抽屉 | cards 页左键点击 | 遮罩 / × / 再点 | 隐藏 |

## 文件清单

| 文件 | 角色 |
|------|------|
| `src/web/cards/index.html` | 页面结构 + CSS/JS 引用 |
| `src/web/cards/app.js` | 侧栏加载 + 视图切换 + 搜索解析 + chip 交互 + CardGrid + 抽屉 |
| `src/web/cards/style.css` | 侧栏抽屉 + 搜索栏 / chip / 抽屉样式 |
| `src/web/shared/card_grid.js` | 瀑布流组件 |
| `src/web/detail/component.js` | CardDetail 组件（抽屉和独立页共用） |
| `src/server/api/views.py` | `GET /api/views` 端点 |
| `src/server/infra/card_views.py` | `card_views.toml` 内存缓存 |
| `config/card_views.toml` | 视图定义（分类 + 条件语法树） |
| `run/generate_card_views.py` | `search_like` → 语法树生成脚本 |

## 依赖的 API

| 端点 | 用途 |
|------|------|
| `GET /api/views` | 侧栏视图导航树（`card_views.toml`） |
| `POST /api/cards/search` | 搜索 / 视图查询（支持 `view` + `or_groups` AND 合并） |
| `GET /api/cards/{dbf_id}` | CardDetail 组件加载单卡数据 |
| `GET /api/cards/{dbf_id}/versions` | 版本差异 tab 填充版本选择器 |
| `GET /api/cards/{dbf_id}/diff?from=X&to=Y` | 版本差异对比 |
| `POST /api/cards/{dbf_id}/queue-regen` | 加入卡图修复队列 |

## 空状态

初始无查询时显示：
- 语法提示（`&` / `:` / `!` / `""` / `「」`）
- 示例链接（点击填入搜索框）
