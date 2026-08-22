---
type: task
created: 2026-08-22
---
# compare 页第四分桶「不变」

## 目标

版本对比页在 added/removed/modified 三桶外增「不变」桶：from 可见 ∧
to 可见 ∧ 精算层无变化的卡（用户裁决 2026-08-22：应该显示）。

## 判据

- 后端枚举层（src/server/api/compare/enumerate.py）分桶逻辑增 unchanged
  桶，可见性语义与现有三桶一致（视图可见性定义见 spec）；
- 前端四桶渲染 + bucket 分隔（复用现有 bucket-sep 机制）；
- web/compare/spec.md 分桶节更新（四桶定义），含"不变是多数桶"的
  分页/排序影响说明；
- 测试覆盖：物理+规则两种增删语义下 unchanged 的判定。

## 关联

docs/specs/web/compare/spec.md（分桶与可见性节——本卡即其 2026-08-19
开放问题的裁决落地）；src/server/api/compare/enumerate.py。裁决出处：
docs/_import/distill-queue.md P4-③ 行（memory 源
project_version_comparison_cards_page.md 的开放问题）。
