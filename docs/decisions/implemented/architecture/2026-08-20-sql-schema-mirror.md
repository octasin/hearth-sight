# Decision: sql/schema 镜像 DDL 从活库生成 + verify_schema 对账（W3 ⑨）

Status: implemented

## Problem

sql/schema/ 与 sql/types/ 自 Q5 定契约起一直空置——"文件 ⊆ 库 + dynamic-columns"的
对账基准无文件、无脚本。迁移计划原文写"从 specs md 提取"，但实查 specs 内是
列/类型/来源/说明的语义表格而非 DDL——从 md 转换有损且会把 specs 的潜在陈旧复印进
"精确形态"。镜像的本义是活库的精确快照，**从活库生成**才成立（生成时若与 specs
表述冲突，恰好暴露 specs 陈旧）。

## Decision

`scripts/verify_schema.py` 双模式：`--sync` 从活库生成/刷新镜像（15 张逻辑表
sql/schema/*.sql——含 PK/FK/DEFAULT 的可读 CREATE TABLE，分区父表标记、
card_asset_data 带 dynamic-columns 头注；复合类型 sql/types/locale_text.sql）；
默认模式对账——镜像列 ⊆ 活库列、库多列仅 dynamic-columns 表合法、**活库逻辑表
无镜像亦违规**（逼覆盖完整）、复合类型属性集全等。分区子表 *_vNNN 不参与。
对账比列存在性不比类型细节：类型漂移靠再次 --sync 的 git diff 显现，属评审。
不进 verify_repo 提交门禁——PG 依赖不阻断提交（对比：⑩ apply 脚本同样手动触发）。
16 份 specs/schema/pg/<table>.md 头部加互链行（"冲突时以镜像为准"）；specs 的
列表格保留为语义文档（来源/说明），不删——精确形态的唯一权威移交镜像。
card_locale.md 为已废弃 spec（且引用已不存在的 card_raw.md），无活表不入镜像，
留作历史记录。

## Alternatives considered

**从 specs md 提取（计划原文）。** 语义表格 → DDL 转换有损；且把 specs 的陈旧复印
进对账基准，镜像失去"活库快照"本义。

**镜像进 verify_repo 门禁。** 每次提交连 PG：PG 停机即无法提交，门禁鲁棒性被外部
依赖绑架；schema 变更频率低，手动对账足够（sql/README 记工作流）。

**类型细节也逐一对账。** 生成即同源，比对恒过；漂移检测交给 --sync + git diff，
不需要第二套比较逻辑。

## Consequences

sql/schema 16 文件 + sql/types 1 文件落位，活库对账 0 违规；新表出现时对账会显式
索要镜像。测试 7 条（渲染↔解析往返 + 对账逻辑分支：缺列/多列需 dynamic 豁免/
无镜像/类型不符）。约束: DYNAMIC_COLUMNS_TABLES 是脚本内常量，新增动态 DDL 表
需同步；镜像默认值串含序列名等 PG 内部表述，可读但不保证跨大版本稳定——
重大升级后 --sync 的 diff 可能较大，属预期。
