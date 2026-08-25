# table_views — 表格视图全链路

`card_views.toml` 的 view 带 `table_view` 字段 → 前端出现卡图/表格切换；
表格数据由 **Python batch** 生成，列配置在 `config/table_views/<name>.toml`。
搜索仍走纯 EXISTS——表格层只负责"给定 dbf_id 列表 → 返回展示数据"。

## 架构原则（2026-08-01/02 定案）

- **PG function 参数化版本，替代 VIEW**：`card_view_*(p_version_id INT,
  p_dbf_ids INT[] DEFAULT NULL)` 返回 TABLE——VIEW 无版本过滤会跨版本
  重复行
- **搜索与渲染分离**：EXISTS 找 dbf_id 与展示数据生成互不污染
- **`table_view` + `table_config` 双字段显式声明**：前者 = 数据函数/模块
  名（有此项 = 前端显示切换按钮），后者 = 列配置文件名；多 view 共享
  同一函数与列配置（standard/wild/all_cards 共用）。用户否决"按命名
  约定定位配置文件"方案——两个独立概念各自显式声明
- **字段驱动前端分支**：view 有 `table_view` → 表格渲染可用；无 →
  CardGrid 瀑布流

## 数据生成：Python batch（PG function 已删）

性能三部曲（全链路实测）：

1. per-row function（stats/class/race 各自函数）——PL/pgSQL 函数是
   optimizer 黑盒，50 行 73.8s；
2. 逻辑内联进主函数 + 过滤作参数传入——107ms（判例入 pg-pitfalls）；
3. **Python batch（2026-08-03 生产迁移）**：一条
   `WHERE dbf_id = ANY AND tag_id = ANY` 批量拉值 + tag_enum/card_race
   内存缓存 + Python 拼装——0.7-4.5ms（6-80×）。`src/server/table_views/`
   包（每视图一模块 + common），startup `load_caches()` 初始化；
   ~~PG function 保留为 fallback~~ **2026-08-25 删除**（用户裁决）：15/15
   视图 Python 覆盖后 fallback 永不触发，属死代码；"Python 坏了还有 SQL
   兜底"是假韧性——漂移的兜底比没有兜底更危险（种族池改造时 SQL 侧字段
   漂移即实证）。库内 14 函数已 DROP、`sql/functions/` 文件已删，git 考古
   可复原；未实现视图现在 table_search 显式报错而非静默降级。

根因：即使内联，15+ 次 `LEFT JOIN card_tag` 在 320 分区表上每行产生
15 次 PK lookup × 分区路由（600+ 次/页）——分区路由固有开销。

## 列配置（config/table_views/<name>.toml）

- 字段：`label` / `width` / `align`；条目顺序 = 表格列序
- **transform 层**：SQL 列到展示列非 1:1——`transform = "text_diff"`
  消费 `diff_sources = ["卡牌描述", "金卡描述"]` 两源列产出一合并列
  （API 层执行后删源列）。变换集中在 API 层（Python 文本工具丰富），
  前端只渲染；列配置自文档；无 transform 列零开销透传；PG 不承担展示
- **`html = true`**：前端跳过 `esc()` 直接用原始 HTML（chips/带标签
  值）；无此标记一律转义
- **`nowrap = true`**：数字/短值列防拆断——表格总宽超出容器时 auto
  布局按 min-content 挤压各列，长文本列的 `break-word` 让数字列
  min-content 塌到 1 字符被优先压扁（"12" 拆两行）；nowrap 列
  前端加 `td-nowrap` 类保底。判例：bg_minions 星级/攻击/生命/份数/金卡检查
  （2026-08-25 用户报排版缺陷）
- **`K_raw` 元数据约定**：chip 列可随行附 `<key>_raw` 原始值——compare
  在套壳前比 raw 判变化（`changed`），不落在展示 HTML 上；search 不
  消费（随行透传）。已接线：all_cards 五 chip 列（card_type/rarity/
  spell_school 为单 tag 值，class 为 `(域, 值)` 元组防 multi-class
  位掩码与单职业值撞域，race 为排序 id 列表且与展示对齐——无 label
  不产 chip 不进 raw）。未接线视图 compare 回退 HTML 等值。
- 长文本靠换行不靠加宽：`td` 去 nowrap、`pre-line` 保留 `\n`（多值列
  每值一行）、`break-word`

## 动态列（bg_dark_gift 协议）

`build` 可返回 `(rows, extra_columns)` 二元组（其余视图返回 list）：
`extra_columns` 为按版本数据计算的动态列定义，table_search 拼接到静态列后，
compare 取两侧并集再拼。dark_gift 的回合列 turn_N/∞ 即此——回合轴 = 池内
4853/4854 的 MIN/GREATEST。行附 `turn_range` 元数据（`{"min", "max"}`，
None = 无下/上限，机器可读），compare 据此做三态渲染，不解析 dot HTML。
∞ 列规则：**4854 缺失即点亮**（不要求 4853 在场——4853/4854 双缺 =
无任何回合限制，判例 #132279 鹰身人之爪，bug-fix
2026-08-25-dark-gift-inf-double-missing-tags）。

## 排序

- **视图默认排序**：view 在 `card_views.toml` 声明 `order_by`；后端
  fallback（请求无 order_by 时用 view 的）是保险丝，前端 order chips
  **可见且是编辑入口**（用户定性 2026-08-22：前端偶尔需要编辑排序）——
  双保险两端都保留
- **dbf_id 兜底不变式**：排序键非唯一 → 跨页 LIMIT/OFFSET 漏卡/重卡
  （判例：61910 被加载两次）。**TOML 显式加** `{ text = "dbf_id" }`
  兜底而非后端隐式补（用户原话"order_by 里面就要加"）
- 种族池排序（`酒馆·种族绑定` / `酒馆·禁用种族` 聚类）：2026-08-25 special 化
  （`bacon_race_pool` / `banned_bacon_race_pool`）——排序键为 LATERAL 聚合的
  sort_order 数组（游戏序），绑定 tag→race_id 归一走 `bacon_subset_race` 表
  （管线抽取自 EntityBase.cs，新种族自动跟进）。**否决硬编码 CASE——"不要写死，
  用你解析出来的字段"**；替换掉的旧 quirk（composite.label 文本字典序块间序）
  随字段迁移消亡，裁决见 decision 2026-08-25-bacon-race-pool-special
- 排序唯一性与两步查询保序见 web/search/spec.md「排序唯一性与分页保序」

## 前端行为

- **默认卡图**：view 有 table_view 时仍从卡图开始——表格是备选视角
  （排序、对比数值），用户明确不要默认表格
- 滚动自动加载（最后一行进视口 400px）+ `_tableLoading` 防重入；
  sticky thead 用 JS 动态 top（`border-collapse: separate` 是 sticky
  生效前提——collapse 下所有主流浏览器不生效）
- 行交互（事件委托于容器，追加行自动响应）：左键开详情抽屉、右键
  新标签开独立详情页
- stats 列无分隔符拼接（`♦️🔵4费4攻3血`）——用户拒绝 `" · "` 分隔符；
  顺序：符文 → 星级 → 费用 → 攻击 → 生命 → 护甲变体
- **chip 列压缩**（2026-08-25 用户裁决：一行恰容最宽 chip、换行可接受）：
  `html = true` 列前端挂 `td-chip` 类（td/th 同款窄内边距 5px，th 另降一档字号——
  表头 `nowrap` 下表头文字本是列宽地板，比 chip 还宽），表格内 `.rc` / `.cat-chip`
  缩小一档。**列宽指定值非终值**：表格 `width:100%` 下指定宽度是分配下限，容器
  盈余被 auto 布局摊派回各列（chip 列虚胖的真根因，用户截图识破）——**长文本列
  不指定 width（auto 列独占盈余）**。**全配置批量套用**（15/15）：chip 列 38px、
  数字列 `nowrap`、描述撤宽 auto。例外：bg_quests / bg_rewards 的 10 个 ban 列
  保留 56px 仅加 nowrap——表头是语义标签（ban野猪人），再收需斜表头类结构改动。
