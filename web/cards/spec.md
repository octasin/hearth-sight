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

- **topbar**: 40px sticky 置顶，品牌名 + 页面标题 + 搜索状态
- **search-header**: sticky `top: 40px`，包含搜索栏 + chip 面板 + 空状态提示。滚动时固定不动，卡片网格在下方滚动
- **card-grid**: CSS Grid `repeat(auto-fill, minmax(180px, 1fr))`, 无列间距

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
| `src/web/cards/app.js` | 搜索解析 + chip 交互 + CardGrid 配置 + 抽屉控制 |
| `src/web/cards/style.css` | 页面专属样式（搜索栏 / chip / 抽屉） |
| `src/web/shared/card_grid.js` | 瀑布流组件 |
| `src/web/detail/component.js` | CardDetail 组件（抽屉和独立页共用） |
| `src/web/detail/style.css` | CardDetail 组件样式 |

## 依赖的 API

| 端点 | 用途 |
|------|------|
| `POST /api/cards/search` | 结构化搜索（CardGrid fetch） |
| `GET /api/cards/{dbf_id}` | CardDetail 组件加载单卡数据 |
| `GET /api/cards/{dbf_id}/versions` | 版本差异 tab 填充版本选择器 |
| `GET /api/cards/{dbf_id}/diff?from=X&to=Y` | 版本差异对比 |
| `POST /api/cards/{dbf_id}/queue-regen` | 加入卡图修复队列 |

## 空状态

初始无查询时显示：
- 语法提示（`&` / `:` / `!` / `""` / `「」`）
- 示例链接（点击填入搜索框）
