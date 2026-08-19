# Decision: card_image 日志三分——证据寻址、运行摘要、过程日志轮转

Status: implemented

## Problem

崩溃取证文件名为 `player_batch_{N}_{crash|missingK}.log`：无版本无运行地址，跨版本同名互相覆盖，
且 `_clean_batch_logs` 在每次运行前主动删除全部取证——证据在下次运行时必然消失。
`render_blacklist` 的拉黑决策无从引用证据；运行结论（missing 清单）只存在于轮转的 5 份过程日志中，
checkpoint 成功后删除，五次运行后"该版本缺了哪几张卡"不可考。

## Decision

日志按角色三分：过程日志 `logs/pipeline/<run>/` 照旧轮转；**证据**改写至
`logs/card_image/v<version_name>/<run_id>/`（目录即地址，永不覆盖，废止运行前擦拭）；
**运行摘要**每次 finalize 后追加 `artifacts/card_images/runs/<version>_<run>.toml`
（scope/collected/missing[]/crash_rendering/duration/evidence_dir，原子写）——state.toml 仍是
"当前指针"（补原子写），runs/ 是不随轮转消失的历史。regen 路径同样传版本名使取证有地址。

## Alternatives considered

**只加时间戳前缀防覆盖。** 有地址无版本——"36.2.2 渲染的取证在哪"仍要翻目录名猜；
v<版本>/<run> 两级才能直接被黑名单 evidence 字段引用。

**把摘要并进 state.toml。** state 是指针（每版覆盖），历史放进指针即丢失；追加式档案与覆盖式
指针必须分家。

**证据也进轮转（保留 N 版）。** 证据体积小价值高，且是黑名单决策的引用目标——轮转断链。

## Consequences

runs/ 与 evidence_dir 已写入 card_image spec；logs 根新增卫生门禁（禁散文件）。
约束: 证据目录不自动清理，长期增长由人工随版本归档裁决；黑名单 evidence 字段引用依赖此寻址
（W3）。
