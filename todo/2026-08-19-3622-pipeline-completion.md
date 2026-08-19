---
type: task
created: 2026-08-19
---
# 36.2.2 管线补全运行（陪同执行，不无人值守）

## 目标

旧仓库停在 card_text 的 ccb 环节，36.2.2 后半程未完成。在新仓库补全运行；
card_text 的 builder 移植按新决定人工/陪同进行（不跑无人值守 ccb）。

## 判据

card_text 以显式决定的 renderer 版本完成 36.2.2 渲染入库；card_snapshot / tag_registry /
card_image 增量跑完；卡图增量正常产出；全程无 ccb 无人值守调用。

## 关联

docs/decisions/implemented/architecture/2026-08-19-no-unattended-ai-in-pipeline.md；
docs/_import/migration-plan-v1.md W3（builder 注册表方案可在本次首演）
