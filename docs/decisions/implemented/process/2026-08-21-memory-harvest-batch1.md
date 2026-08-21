# Decision: 记忆收割启动——~/.claude memory 冷冻入 _import + 首批蒸馏 10 篇

Status: implemented

## Problem

ZCode 不读 `~/.claude`，旧 Claude 私有记忆层（415 篇 / 2.6MB，索引 MEMORY.md
持续更新至 2026-08-19）不收割即失忆（迁移计划 §1.9 / W1.8）。

## Decision

- 整目录冷冻拷贝至 `docs/_import/claude-memory/`（豁免校验的隔离区），并建
  `INVENTORY.md` 可查清单（415 条 checkbox，蒸馏一篇删一篇、勾一项记去向）。
- 首批蒸馏 10 篇**活跃 feedback 条目**（Q10 推荐路径：活跃先蒸馏，冷条目用到再捞）：
  - 7 篇技术规则 → 根 AGENTS.md 新增「工程 Do/Don't」节（查 PG 前验 schema /
    冒烟后才算完成 / 不加补偿扫描 / 一次性数据修复不改代码 / 异常不静默吞且
    Boolean 不承载第三态 / 不用弱论据填论证）；
  - 2 篇方法论 → `~/.zcode/AGENTS.md`（先查证再否决用户、多 agent 对立辩论裁决）；
  - 1 篇（discuss_before_fix）判重：用户级「逐轮细化」已覆盖，去重删除。
- 剩余 405 篇留在冷冻区渐进蒸馏（长尾卡片 todo/2026-08-19-p4p5-longtail.md），
  `_import/claude-memory/` 清空即收割完成。

## Alternatives considered

**一次推完 415 篇。** 否决：Q10 已裁——按 MEMORY.md 索引挑活跃条目先蒸馏，
冷条目用到再捞；一次推完产出的蒸馏质量无法逐篇过对抗检验。

**project/ 90 篇 decisions 回填先行。** 否决本批顺序：feedback 规则影响每次
协作，复利最高；project 回填需逐篇核对现状是否已变，成本更高，留后续批次。

## Consequences

根 AGENTS.md 多一个 Do/Don't 节（批次追加制，来源标注 claude-memory）；
新条目蒸馏时须先对照现有 AGENTS.md 去重（本批即有 1 篇纯重复）。

来源: _import/claude-memory/feedback/（feedback_verify_pg_schema_before_query /
feedback_exception_swallowing_audit / feedback_no_compensation_scans /
feedback_data_fix_over_code / feedback_empirical_verification /
feedback_weak_performance_arguments / feedback_no_padding_arguments /
feedback_discuss_before_fix / feedback_adversarial_debates /
feedback_verify_before_dismissing，共 10 篇已删）
