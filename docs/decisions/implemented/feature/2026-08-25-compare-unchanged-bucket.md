# Decision: compare 页第四桶「不变」（unchanged）

Status: implemented

## Problem

compare 页原来只枚举 added / removed / modified 三桶——三桶是「变更」的
划分，但版本对比页的语义不只是"哪些变了"，"哪些没变"是对照样。2026-08-19
spec 落地时把「不变卡是否显示」留为开放问题，2026-08-22 用户裁决：应该
显示（裁决出处 docs/_import/distill-queue.md P4-③ 行）。

## Decision

- 枚举层增第四桶 **unchanged = both \\ modified**（两边可见 ∧ 四表粗筛均
  无变化），零额外查询——修改判定本就算出 modified，补一个集合差即可。
  四桶从此构成 `s_from ∪ s_to` 的完全划分（原三桶只覆盖变更子集）。
- **判定口径与 modified 同源（枚举层粗筛）**：粗筛无变化 ⇒ 精算层必无
  变化（asset 粗筛比全 14 locale ⊇ 精算的 zhCN，text/tag/set 两层语义
  一致），因此 unchanged 卡跳过精算层、`diff = null`、前端渲染单侧
  `current` 图不并排；仅非 zhCN locale 变化的卡沿用既有"粗筛宽松宁可
  多报"口径落 modified（精算 diff 为空），不落 unchanged。
- 默认桶序 `removed → added → modified → unchanged`，unchanged 排最后；
  bucket-sep 分隔条复用现有机制（group 回调按 bucket 变化切行）。
- API 契约：`buckets` 增 `unchanged` 键；`cards[].bucket` 增
  `"unchanged"` 值；unchanged 卡参与搜索过滤与 `order_by` 排序（恒在
  `p_to`，恒用 to 值，无回退分支）。

## Alternatives considered

**unchanged 用精算层逐卡判定**——卡片判据字面是"精算层无变化"，但精算
层是每页 ≤50 张的按需计算，枚举层是全量集合代数；对 ~35,700 张卡逐卡
精算等于把集合 SQL 换成 N 次行级对比。粗筛无变化在数学上蕴含精算无
变化，精算口径用不上，只在 spec 里记清蕴含关系与仅非 zhCN 变化的
边缘归属。

**unchanged 桶默认折叠/开关懒加载**——多数桶折叠可省加载，但用户裁决
是"应该显示"，且瀑布流按 50/页增量加载本无一次性渲染压力；加开关是
无裁决背书的 UI 状态复杂度，不作。

**total 维持三桶变更数、unchanged 只给 buckets 计数**——分页语义分裂
（total 与 cards 列表不对应），前端无限滚动要特判；四桶统一进分页更
简单，代价只是 total 数字变大（文案已相应改）。

## Consequences

- `total` 从变更数（数百）变为全库量级（v321→v322 无视图实测 35,713），
  状态行从「N 张卡牌变更」改为「N 张卡牌 · 增 X · 删 Y · 改 Z ·
  不变 W」。表格模式固定只取前 200 行的既有行为下，unchanged 默认序
  排最后不可见，需 `order_by` 或瀑布流翻页到达——spec「不变是多数桶」
  节已记该影响，未改表格加载行为（独立问题，无裁决）。
- 枚举缓存值形状增 `unchanged` 键（进程内缓存，随进程重建，无迁移）。
- 实测（v321→v322 无视图）：added 0 / removed 0 / modified 302 /
  unchanged 35,411，四桶不交且并集 = 35,713，完全划分成立；带
  bg_minions 视图：3 / 2 / 60 / 211 同样成立。
