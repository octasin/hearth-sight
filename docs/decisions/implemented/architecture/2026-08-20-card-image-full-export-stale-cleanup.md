# Decision: card_image 全量导出幽灵图清理——以磁盘实况为基准算 deleted（W3 ④）

Status: implemented

## Problem

全量路径（`step_collect_dbf_ids` full 分支）返回 deleted=∅：finalize 是覆盖式（staging →
current 逐文件覆盖），只处理同名文件，游戏已删除卡的 webp 永远不会被任何步骤碰到——滞留
current/ 且计入 `webp_count`（漂移），previous/ diff 视图也不显示"这次转移消失了哪些卡"。
增量路径用"上一版 EXCEPT 这版"算 deleted，链路健康；缺口仅在全量，而全量恰在 state 丢失/
current 空/PG 单版本时触发——最缺"上一版"参照的场景。实测现状零残留（PG 最新版 35713 卡
vs current/ 29047 基 dbf，差集=0；webp_count 32110 与文件数一致），属潜伏 bug 非现行损害。

## Decision

full 分支以 `current/` 磁盘实况为基准补算 deleted：现存 `*.webp` 的 dbf 基集（变体名
`_bgs/_hero` 归并到基 dbf）− 新版 dbf 集 = 已删卡，并入 deleted_ids 走 finalize **既有**链路
（old_set 入 previous/ 留档 → current/ 无条件移除，无 delivered 守卫）。无法解析为 dbf 的
文件名保守不删。增量路径不动（PG EXCEPT 已验证）。黑名单卡在 dbf_ids 中（entries 稍后
才过滤），旧图保留，不误判为幽灵。

设计前提（用户声明，入档备查）：本工具单人自用、非在线服务——服务连续性不是设计目标，
但不可重渲性（finalize 崩溃安全语义）独立排除 wipe-first。另：render_blacklist 的定性是
**失败报告降噪**（已知会失败的卡跳过，免反复看报告），非旧图保护机制——该定性在 ⑤ 改写
render_blacklist spec 时成文。

## Alternatives considered

**finalize 后 wipe current、staging 接管（用户提议）。** staging 在全量时是故意不完整的：
missing/crash_retry（临时渲染失败）与黑名单卡不在其中，wipe 即销毁它们的最后好图；
且需推翻已 decision 化的崩溃安全 finalize 语义及其测试，换来的只是省一次差集。

**全量也用 prev_version EXCEPT 算 deleted。** 全量触发的三种场景恰是 prev 链不可靠的
场景（state 丢失时无从判定上一版是谁）；磁盘文件是唯一可靠的实况基准。

**维持现状。** 一旦 state 丢失触发全量、且此前游戏删过卡，残影进场永久滞留。

## Consequences

全量导出终态 = 新版卡集 ∪ 未重渲卡的最后好图；幽灵先进 previous/（diff 可见"消失的卡"）
再出 current/；webp_count 恢复准确。测试 4 条新增（磁盘幽灵检测含变体归并 / 空 current /
非数字文件名保守 / 黑名单卡非幽灵）。约束: 幽灵检测只在 full scope 跑——本修复不回溯清理
增量路径的历史残留（今日实测为零；若有，一次全量即清）。
