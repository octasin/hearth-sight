# Decision: compare 表格 transform 列（描述）v2 合成——金卡段仅有版本故事时显示

Status: implemented

## Problem

compare 表格模式对 `transform = "text_diff"` 派生列（bg_minions / bg_buddies 的「描述」，
`diff_sources = ["卡牌描述", "金卡描述"]`）恒空：transform 的执行方只接在 search 路径
（table_search.py 服务端合成后删除源列），compare 路径直接取行里不存在的键，且该列因
`html = true` 被列分类归为 chip 拆成两个空物理列——静默失败。

## Decision

compare 的 `_build_compare_row` 对 `transform = "text_diff"` 列走专支（`_diff_transform_cell`），
两源逐对做版本 diff 后分段拼为**单列不拆**：

- 普卡段恒显示（`_diff_text_cell`：变化 → 字符级 diff chip，未变 → to 侧值，单侧 → 单值）。
- 「金卡」块（`desc-golden`，另起 block + 小标签）仅当金卡描述**有版本故事**时显示：
  金卡描述版本间有变化，或物理增删单侧按可见侧 cards 页折叠约定（可见侧金卡非空且 ≠ 该侧普卡）。
- 金卡≠普卡但两边没变 → 折叠金卡段。

数据依据（lab 2026-08-25-compare-transform-desc，26.2~36.2 全 .2 系列版本对 × 两视图，
12,005 行）：金普静态差异率 92-95%（v1 两侧并集方案 = 行行双块噪音）；v2 金卡块仅
14%（bg_minions）/ 0.8%（bg_buddies）；金卡单变（普卡没变）35 例真实存在 → 金卡判定
必须独立比金卡自己，不能挂靠普卡变化；金卡空 0/12,005（空守卫理论性）；金卡=普卡 6.9%。
真库验收：bg_minions v321→v322 金卡块 39 行、bg_buddies 0 行，与 lab v2 统计逐数一致。

## Alternatives considered

**v1（两侧并集：任一侧金卡≠普卡即显示金卡块）**：对齐 cards 页折叠约定的并集版，但金普
静态差异几乎恒真 → 92-95% 行双块，纯噪音，被数据否决。

**合一渲染（金卡轨道标注叠加进版本 diff，单文本流）**：range 层复合技术可行（两个 diff 都在
plain 层算 opcodes，零件现成），但信息层撞墙——单轨流装不下四值（旧普/新普/旧金/新金）必丢
一角；双标记 token 是常态（58% 变化行的版本变化字符与金卡差异字符重叠）；金卡状态翻转需
第三种标记（diff-of-diff）。裁定不采纳，触发器：compare 实用后仍感双块割裂再议。

**后端把空 diff 折叠为 null 交前端判**：让 `diff = null` 混载两种语义（无两版可比 / 有但无变化），
破坏 API 契约，否决。

## Consequences

金普静态差异（当前态信息）在 compare 表格不再可见——cards 页表格与单卡详情仍完整承载。
约束: 金卡块显示条件作用于"金卡描述自身的版本变化"，若未来 transform 语义扩展到非金卡
的第二源，需重审折叠约定。
