---
type: task
created: 2026-08-23
---
# tests 套件重写战役（普查式，时间盒 08-23~24）

## 目标

以 specs/decisions 为意图源逐文件重写全部 54 个测试文件，存量隔离于
docs/_import/legacy-tests/（git 锚 ef54802）；顺序 pipeline(19)→server(10)→
infra(18)→search(2)→scripts(3)+card_image(2)，逐子树在台账标已落。

## 判据

- 54 文件全部换入：新文件带意图源标注，每个提交全量 pytest 绿（校准后节奏：
  每文件定向跑 + 每批次提交全量跑）；
- 每批次经独立 subagent 复核认可（意图忠实度/台账分类/突变验证），判决入台账；
- 台账分类完备（行为一致/实现细节/空洞/hop + mock 路径判定），按证据分级
  蒸馏成报告 decision；
- AGENTS.md 测试基线行按实际数字刷新；docs/_import/legacy-tests/ 副本删除。

## 关联

docs/decisions/implemented/process/2026-08-23-tests-rewrite-campaign.md（风格规则
与战役机制）；docs/_import/legacy-tests/LEDGER.md（进度真身）；熔断：08-24 中午
盘点，糊不完按目标节顺序砍尾、余项转卡。
