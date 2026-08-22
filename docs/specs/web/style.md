# style — 共享视觉语言

项目所有 Web 页面的统一设计语言。Card browser 和各类编辑器共用同一套 token 和通用组件约定。

## 定位

- **本文件**：设计决策记录——颜色选型理由、token 使用约定、组件的跨页面行为要求
- **CSS token 文件**（`src/web/shared/tokens.css`）：可执行约束。所有页面必须 import，颜色/间距/圆角/字体从 CSS 变量取，禁止硬编码
- 本文件是 canonical 视觉定义（lab 原型系一次性实验，已删）

Token 全部采用语义命名——变量名表达**用途**而非色值。改色不改名。

## 数据驱动色板（OKLab，CSS 域）

token 之外还有一套**随数据走的色板**（identity chip 职业/系列色、stats
数值色、表格种族列）——颜色是数据属性（随卡/随字段变），不走语义
token。体系（2026-07-29 定案，2026-08-03 class 化）：

- **OKLab 存储**：色表只存 `(a, b)` 色度对，L 与用途分开为常量——
  （OKLab 与 OKLCH 是同一空间的笛卡尔/柱面两坐标系——Ottosson 2020
  提出，CSS Color 4 两者皆收〔2026-08-22 检索核验：W3C css-color-4
  定义 oklch() 为 Oklab 柱面坐标模型；MDN 同〕；本仓取笛卡尔参数化：
  固定 L 分档 + 色度对，2026-08-22 裁决不迁移 oklch——等价空间零视觉
  收益，(a,b) 正贴合用法）——
  identity chip `bg=0.95 / fg=0.34`，stats 另有 fgValue/fgLabel 档；
  CSS `oklab(L a b)` 原生渲染，零运行时转换（stats.py `_oklab_css`、
  identity_chips.css 自定义属性拼接）。8-03 起 identity 从 inline
  oklab 改传 CSS class 名
- **职业色来源 = 卡框纹理自动提取**（2026-07-29 终案）：从
  `Card_Inhand_Minion_*.png`（11 职业 + Generic 中立）种子扩散+交集
  掩码提取，替代品牌色方案
- **stats 按语义配色**（费用蓝/攻红/生绿/耐久琥珀/护甲钢蓝灰）；
  BG quest 系数统一中性棕——"都是调参，不需要每个系数单独配色"
- **表格种族列** = 种族→职业色映射（bg_races 的 `_RACE_COLORS`）
- **域边界**：本体系只覆盖 CSS 域。ECharts/canvas 不认
  oklab()/oklch()——图表系列色走 hex 常量（editor-trend.js），
  两域分立，勿试图统一

（记忆源文件名 race_color_**oklch** 系误名——代码与内容均为 oklab，
2026-08-22 核实。）

## 设计来源

[炉石传说官方酒馆战棋页面](hs.blizzard.cn/battlegrounds)的视觉语言：羊皮纸基底 + 深棕文字 + 暗色导航栏 + Belwe 标题字 + 方正兰亭黑正文。

## 颜色 token

全部语义命名。CSS 变量定义时赋具体色值，此处只约定使用场景。

### 亮色主题（默认 `:root`）

| token | 场景 |
|-------|------|
| `--color-surface` | 页面底色 |
| `--color-surface-raised` | 卡片、输入框、面板底色（比 surface 稍亮） |
| `--color-surface-nav` | 顶部导航栏底色（暗色，与亮色正文区形成反差） |
| `--color-surface-hover` | 行/项 hover 底色 |
| `--color-surface-dark` | drawer / sidebar 深色面板底色 |
| `--color-text` | 正文色 |
| `--color-text-secondary` | 次要/辅助文字 |
| `--color-text-muted` | 占位提示、禁用态文字 |
| `--color-text-inverse` | 暗色底上的文字（nav / drawer） |
| `--color-border` | 明显分割线 |
| `--color-border-subtle` | 细微分割线 |
| `--color-accent` | 强调/选中态/链接 |
| `--color-accent-highlight` | 高亮/品牌金色点缀 |

### 状态色

不参与上述 token 体系，独立命名：

| token | 场景 |
|-------|------|
| `--color-status-new` | 新增/成功 |
| `--color-status-changed` | 变更/警告 |
| `--color-status-error` | 删除/错误 |
| `--color-status-pending` | 待处理/未知 |

### 深色面板

深色面板内部 section 的底色和边框使用 `--color-surface-dark` 基础上的半透明白色叠加，此处不设独立 token——由各面板自行用 `rgba(255,255,255, ...)` 调节。

## 字体 token

| token | 场景 |
|-------|------|
| `--font-display` | 标题字体栈（Belwe Bold → Georgia → serif） |
| `--font-body` | 正文字体栈（方正兰亭黑 → Noto Sans SC → 系统黑体） |
| `--font-mono` | 等宽字体栈（monospace） |

字号用阶梯命名：

| token | 场景 |
|-------|------|
| `--text-xs` | 标签、badge、辅助标注 |
| `--text-sm` | 次级信息、表内文字 |
| `--text-base` | 正文基准 |
| `--text-md` | 搜索框、卡片名 |
| `--text-lg` | 标题 |

## 间距阶梯

| token | 场景 |
|-------|------|
| `--space-xs` | 紧凑间距、chip 内边距 |
| `--space-sm` | 表格内间距、字段间 gap |
| `--space-md` | 块间标准间距 |
| `--space-lg` | section 间距 |
| `--space-xl` | 页面水平 padding |

## 圆角阶梯

| token | 场景 |
|-------|------|
| `--radius-xs` | 小按钮、input 内框 |
| `--radius-sm` | 标准圆角 |
| `--radius-card` | 卡片、面板 |
| `--radius-pill` | chip、toggle |

## 阴影

| token | 场景 |
|-------|------|
| `--shadow-card` | 静态卡片浮起 |
| `--shadow-card-hover` | 卡片 hover |
| `--shadow-panel` | 深色 drawer/panel 展开 |

## 通用组件约定

### 导航栏（topbar）

- 高度 40px，`--color-surface-nav` 底色，sticky 置顶
- 左放品牌名（Belwe Bold）+ 模块切换入口，右放操作按钮
- 文字使用 `--color-text-inverse`

### 页面标签栏（tab bar）

- `--color-surface` 同色系浅底色，下划线指示当前 tab
- 用于模块内子分类切换

### 按钮

三档视觉权重，共享相同圆角和字号：

| 权重 | 样式 | 场景 |
|------|------|------|
| primary | 深色实底 + 反白字 | 主要操作（保存/确认） |
| secondary | 边框 + 透明底 | 次要操作（取消/重置） |
| ghost | 透明 + hover 变色 | 工具栏图标按钮 |

### 输入框

- `--color-surface-raised` 底色，2px border
- focus 态 border 变为 `--color-text` + 外发光
- placeholder 使用 `--color-text-muted`

### Chip / Tag

- 圆角 pill，`--text-sm` 字号
- 激活态深底白字，禁用态浅底 muted 文字
- 交互模型：左键 toggle，右键删除（无 × 按钮）

### 表格

- 表头：`--color-text` 文字 + 2px solid bottom border
- 数据行：1px `--color-border-subtle` 分割
- hover 行底色 `--color-surface-hover`
- 首列左边距对齐页面 `--space-xl`

### 状态标记（status badge）

小号文字 + 圆角色块。四个标准色对应 `--color-status-*` 变量，额外文字色在 CSS 中硬编码为 white 或 muted。

### 深色面板（drawer / detail panel）

- 底色 `--color-surface-dark`，文字反转为 `--color-text-inverse`
- 内部 section：`rgba(255,255,255,.04)` 底 + `rgba(255,255,255,.06)` 分割
- section title：uppercase + 低透明度

## 编辑器特有组件

以下组件为编辑器页面通用，card browser 不使用。

### 表单字段（form field）

- label 与 value 上下或左右排列
- 必填字段 label 后加红色星号
- 校验错误在字段下方红色小字提示

### 筛选列表（filterable list）

- 顶部搜索输入框 + tab/filter 过滤
- 列表项左侧 status icon，右侧主要信息
- 支持多选批量操作

### Diff 对比

- 旧值：删除线 + `--color-status-error`
- 新值：`--color-status-new`
- 行背景用对应色相的低透明度叠加

## 实现约束

- CSS 色值、间距、圆角必须来自 token 变量，禁止硬编码
- token 定义集中在 `src/web/shared/tokens.css`
- 每个页面 import token.css + 定义自己专属的组件样式
