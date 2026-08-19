---
type: task
created: 2026-08-19
---
# P3 验证与旧仓库冻结

## 目标

证明新位置对同一 PG 与外部环境行为等价；通过后冻结 D:\code\hearthstone。

## 判据

全量 pytest 新旧失败集合一致（基线 6 条已知失败 + 8 条环境跳过）；管线干跑各 step 幂等跳过；
web 首页/搜索/详情/tag 编辑器冒烟通过；旧仓库宣布只读并记录冻结日期。

## 关联

docs/_import/migration-plan-v1.md W5 验证节 / §1.7 测试基线
