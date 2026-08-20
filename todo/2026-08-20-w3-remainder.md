---
type: task
created: 2026-08-20
---
# W3 改造余项（36.2.2 已落项除外，逐项独立 decision）

## 目标

已落：管线去 ccb+门禁、日志三分、finalize 崩溃安全、bin 分目录、六槽移植。
余项清单：①tools/src 扁平化 + injected→alphatool 归位 + build.py/MANIFEST；
②已落 2026-08-20（读回守卫逐键+总数，范围实为 2 个 registry——builder_coverage 人工维护管线只读，decision: 2026-08-20-registry-write-readback-guard）；③已落 2026-08-20（阈值按 entries+全套实测
动态计算，decision: 2026-08-20-card-image-disk-threshold-dynamic）；
④已落 2026-08-20（全量路径幽灵检测：current 磁盘基集−新版卡集并入 deleted，
decision: 2026-08-20-card-image-full-export-stale-cleanup）；⑤已落 2026-08-20（evidence 可选字段 + 定性/取证树契约成文 + 死代码 save_blacklist 删除，
decision: 2026-08-20-render-blacklist-evidence-field）；⑥已落 2026-08-20（regen 摘要入
runs/ 同档案 + 核心一致性守卫 + NameError 修复，decision: 2026-08-20-regen-run-summary）；
⑦已落 2026-08-20（PLAYER_LOG 全局测试隔离 + 取证目录惰性创建，decision: 2026-08-20-player-log-test-isolation）；⑧已落 2026-08-20（verify_repo 新鲜度报告非门禁，首跑列 17 个迁移日偏斜 step，decision: 2026-08-20-spec-code-freshness-report）；
⑨已落 2026-08-20（活库生成 15 表+1 类型镜像 + verify_schema 对账/--sync，decision: 2026-08-20-sql-schema-mirror + 信任模型闭环 2026-08-20-schema-mirror-trust-model）；⑩已落 2026-08-20（事务回滚式 dry-run + --apply，decision: 2026-08-20-sql-functions-apply-script）；
⑪已落 2026-08-20（hop 钉名 fixture，decision: 2026-08-20-search-hop-tests-hermetic）；
⑫已落 2026-08-20（report-only-commands-run 入 AGENTS.md，decision: 2026-08-20-report-only-commands-run）
（agent 汇报只列实际跑过的命令与结果，不转述未亲验的基线/状态——吸收 dsh
"report only commands run"）。

## 判据

每项一个提交配一条 decision（bug-fix/architecture/process 相应分类）；
全量回归基线同步演进（当前 1206 passed 全绿，⑪ 落地后）。

## 关联

docs/_import/migration-plan-v1.md W3（详细论证；P0-P3 已完成，2026-08-20）
