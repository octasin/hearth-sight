# Decision: schema 镜像信任模型——变更者维持 + 管线挂钩 + 手动 DDL 五规矩

Status: implemented

## Problem

用户质疑 ⑨ 首版的命门：**镜像的价值若依赖"每次读前查一遍 PG"，则与没做无异**（信任
成本等于直连）。specs 能免于此难是因为与代码同在 git、可互查历史；镜像只有单侧在
git，必须显式回答"凭什么信"。另一面：管线里谁动 schema 需查实——全管线 DDL 分三桶：
改列结构仅 card_asset_data 的 `_migrate_table` 一处（动态加列）；建分区 DDL 按契约
不入镜像；幂等建表首跑后不再变。即镜像漂移源唯一且高频（每版本可能加列）。

## Decision

镜像重新定位为**schema 变更的 git 审计层**，不承诺"随时可信的当前态"；信任模型 =
**变更者负责维持**（与 spec 同提交纪律同构）：

- **管线挂钩**（核心逻辑迁至 `src/infra/schema_mirror.py`，CLI 退为薄壳）：
  card_asset_data step 运行**前置** `precheck`——全库对账，漂移 fatal（"活库中不存在
  该表"豁免：全新库 bootstrap 与 step 顺序造成的缺席是常态，删表类违规留给手动对账）；
  DDL 落定**后** `sync_after_ddl`——刷新镜像随版本运行提交入库，**git diff 即该次
  运行动态加列的审计日志**。
- **手动 DDL 五规矩**（sql/README 成文）：方向（唯一写者 --sync）/ 执行（psql 直行、
  不建迁移框架、原文不存档——结果进镜像理由进 decision）/ 同提交包（镜像 diff +
  语义 spec + decision）/ tripwire 强制（新表无镜像、固定表多列必炸；忘了的由下一次
  管线前置对账拦截）/ 删表（sync 只增改不删，手动对账报告指出后随规矩三处理）。

## Alternatives considered

**维持纯手动（⑨ 首版状态）。** 信任链缺维持者，镜像必然滞后成 folklore——用户质疑
成立，被否。

**pika 式指纹锚（pipeline_meta 存 schema 指纹与 git 比对）。** 机制最重；比对仍需连 PG，
只是把"查一遍"换个形式；对单人仓过度。

**对账进 verify_repo 提交门禁。** PG 停机即无法提交，外部依赖绑架门禁鲁棒性；管线前置
对账已提供机械触发点。

## Consequences

每次版本运行 = 一次全量 schema 检查点：上一轮以来的任何漂移（含手动遗漏）在渲染前被拦；
动态加列自动留档。后来者（agent 会话）的信任链 = README 写明"镜像由变更路径机械维持"
→ 默认信任 git 内容；做 schema 决策时一条命令复核（30 秒）。测试 10 条（往返/对账分支
+ 挂钩：漂移 fatal/缺表豁免/sync 调用）。约束: precheck 每次运行多一轮 PG 查询（毫秒级）；
"活库中不存在该表"在管线侧不设防，删表漂移仅手动对账可见。
