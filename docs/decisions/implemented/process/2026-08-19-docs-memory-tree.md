# Decision: docs 记忆单树与权限矩阵

Status: implemented

## Problem

旧项目文档区分 knowledge/ 与 specs/ 两个顶层，按"当初谁写的"而非"什么东西"分类。knowledge 规则
只管读不管写，AI 放权两次后彻底失控（quality gate 堆叠 50 份、批处理脚本混入结论区）；specs 与
代码的同步纯靠自觉，漂移无校验。反例是 `~/.claude` 私有记忆层零纪律却长成 415 篇的真知识库——
AI 默认写入的地方赢。docs/game 与 backups 的 Strings 双真相无派生声明。

## Decision

docs/ 单树五子树（specs/notes/decisions/game/tools）加 `_import/` 冷冻区；一张权限矩阵
（谁可写/何时写/谁校验）在 docs/AGENTS.md；卫生规则由 scripts/verify_repo.py 强制；
game/tools 声明派生关系、只读。外部记忆收割一律先进 _import（豁免校验、只进不出、蒸馏即删）。

## Alternatives considered

**保留双顶层各治各的。** 现状证伪：pg-pitfalls 混在 knowledge、设计决策内嵌在 specs，两地都
发生串门；且两套 README 两套口径的治理成本高于一张矩阵。

**建中央 INDEX.md。** dsh 有"生成索引又删除"的先例（合并热点+维护负担）；手写索引必腐。

**全靠入口文件约定。** 纯纪律在本项目历史中存活率 0%。

## Consequences

入口文件行数受限（有界加载机制化）；改规则先于改内容；ZCode 切换后 ~/.claude 记忆有收割落脚点。
约束: 单人+AI 结对场景；多人协作需补 proposed 生命周期与评审门禁。
