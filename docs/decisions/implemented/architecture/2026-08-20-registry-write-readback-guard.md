# Decision: registry 写入读回守卫——人工字段保全的机械保证（W3 ②）

Status: implemented

## Problem

两个管线再生成 registry（tag_registry / card_asset_registry）的合并逻辑靠代码期望保全
人工标注——step5_merge 的 preserve-list 若有 bug（或未来重构引入），人工命名/别名/描述
会被静默冲掉，只剩 `.old.toml` 事后兜底（且需人发现）。迁移计划原文"三个 TOML registry"
计数有误：builder_coverage.toml 文件头自述"人工维护，管线只读"（无再生成路径，无冲掉
风险），card_views/composites/special_fields 仅服务端消费——**守卫范围为 2 个**。

## Decision

`infra/registry_guard.assert_human_fields_preserved`：两个写入 step 在动活文件**之前**，
写 `.tmp` → `tomllib` 解析回读（连序列化一起验）→ 断言活文件基线的每个非空人工字段
在解析结果里**逐键值不变**、非空总数不降 → 全过才 `活文件→.old`、`tmp→正式`；断言失败
fatal、tmp 清除、活文件原地未动。比迁移计划的"数量 ≥"强一档（数量比挡不住值被换）。
人工字段清单（按合并代码既有 preserve 逻辑 + 写者核实提炼）：
- card_asset_registry：name / aliases / description
- tag_registry：name / aliases / description / enum_ref / bit_enum / bool_kind / acknowledged
排除项及理由：`type`/`order`/`game_tag_name`/`first_seen_version`/`card_count`/`status`
为管线字段（可自由覆盖）；**`review_reason` 虽是人工起源但管线有合法转移**（退役 tag
复现时写入、状态回落时清除），值不变断言会误伤，不入第一版。写入顺序顺带修正：原实现
先挪活文件再写 tmp（活文件存在空窗），守卫介入后活文件直到校验通过才动。

## Alternatives considered

**仅数量比（迁移计划原文）。** 挡不住"名字被换成另一个名字"——保全的对象是值不是计数。

**对 .old.toml 做事后 diff。** 事后兜底已存在且保留；事前断言把拦截点提前到损害发生前，
两者互补不互代。

**status 也入守卫（done 不降级）。** 状态机转移规则复杂（pending↔done×game_tag 变更），
锁值需逐转移枚举合法路径，第一版不做，待真实事故或状态机成文后再加。

## Consequences

人工字段保全从代码期望升级为机械保证；守卫失败 = 合并/序列化 bug 的显式信号而非静默
数据丢失。测试 8 条（守卫单测 5 + 两写入步骤接线 3：丢值阻断/丢 triage 字段阻断/正常
写入通过且 .old 落盘）。约束: 新增人工字段时须同步两处（写入 step 的字段清单 + 守卫
调用参数）；守卫基线取活文件现场解析，不信任内存中的旧数据副本。
