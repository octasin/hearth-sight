# Decision: detail「版本差异」tab 改为类 history 表格渲染——diff 定位为快速常用入口

Status: implemented

## Problem

卡牌详情页「版本差异」tab（任意两版对比）比「版本历史」难用：四手风琴（Tags/Asset/Text/Set）
全量渲染未变化条目（tag 多的卡几百条灰行淹没真变化）；无字符级 diff（diff 端点未接
`_enrich_*`，长文本变更只给裸 `旧 → 新`）；布局语言与 history 的紧凑表格（版本|来源|字段|值比较
+ 内联 diff_html）分裂。

性能实测（2026-08-25）反推定位：history 端点 ~650-750ms（四条无版本条件查询打满 322 分区，
逐分区索引探测 ~100ms/条，随分区数线性涨；dbf_id 索引已在场、并行 append 无效）；diff 端点
~140ms（8 次单分区点查 ~1.5ms，贴框架地板）。**diff 是唯一把 PG 成本打到 0.2ms 量级的查询
形态，应为常用入口**——但可用性拖了后腿。

## Decision

**diff = 任意版本对的 history 格式**（用户裁决 2026-08-25）：

- 后端：`get_card_diff` 对 text/asset 条目跑 `_enrich_text_diffs` / `_enrich_asset_diffs`
  （与 history 端点、compare 表格同源）——三个 diff 表面（detail history / detail diff /
  compare 表格）自此共享同一套纯函数与视觉语言。CardDiff sections 是 property（每次访问
  重算），handler 捕获一次再 enrich/返回。
- 前端：diff tab 弃四手风琴，改 history 同款紧凑表格（`来源 | 字段 | 值比较`，版本对显示在
  表头上的头部条）；只渲染 changed 行（扁平化复用 `CD._flattenHistoryEntry`，提为共享）；
  未变化条目收进可展开折叠条（保留全量语义的出口）。旧 `diff-entry-*` / `diff-stats-*`
  样式族与孤立 `makeAccordionSection` 一并清除。

## Alternatives considered

**两 tab 合一（history 顶加自定义版本对选择器）**：单一入口更省 tab，但 history 的
"相邻对串行叙事"与自定义对的"净变化单块"（A→B→A 改回时 history 两条、diff(A,C) 为空）
语义混在一张表有混淆风险；等统一后的 diff tab 实际用起来仍嫌切换烦再上（显式触发器）。

**保留四手风琴仅补 diff_html**：只治字符级 diff 缺失，全量未变化条目的噪音主体不动。

**history 四表查询并行化**：端点 ~750→~400ms，值得做但属独立优化（不动渲染），且不改变
"diff 更快"的格局——PG 侧三个数量级的差距摆在那里。

## Consequences

detail 页三 tab（展示/raw/text）不变；「版本差异」默认自动加载最新相邻对（既有行为保留）。
约束: 未变化折叠条按扁平化选择（Base 三源 + tags）计数，与 API 全量条目数（含
plain_text/export_text 等）不同口径——折叠条是展示出口不是数据完整性声明。
