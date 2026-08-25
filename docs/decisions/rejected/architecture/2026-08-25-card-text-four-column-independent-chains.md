# Decision: card_text 四列生成独立后处理链（不作）

Status: rejected — 列间血缘本已合规（无互推），提案字面形态与"build_text 单趟同源"
原则冲突；可独立的部分（后处理链提取）是纯组织性重构，触发器前无兑现点

## Problem

todo 2026-08-22-card-text-independent-columns：card_text 四列（raw/html/plain/export）
现状是单趟混装——三个衍生列共用 `build_text()` 输出的同一内存串，后处理链内联在
`_render_one` 同一段代码里（main.py:286-298），动任何一列的后处理都与其余列的
代码纠缠。提案：每列从 `build_text()` 输出走自己的后处理函数链，列间零共享
中间步骤。存储侧对偶（衍生列禁互推）已于 2026-08-22 定原则（spec 修复原则段），
本卡问生成侧是否要解耦。

## 评估结论（2026-08-25，代码实证 main.py + spec 对照）

**血缘已合规，纠缠只是代码局部性。** 实际代码三列都从共享中间产物
`html_text`（build_text 输出）各自组合自己的链：html =
`_normalize_newlines(strip_layout_markers(t))`；plain =
`_normalize_newlines(strip_html_tags(strip_layout_markers(t)), replacement="")`；
export = `brace_escape(t)`。没有任何一列读另一列的**列值**（plain 不吃
html_by_loc 存储值）——"衍生列禁止互推"在生成侧已满足。共享的是源串与
两处重复的 `strip_layout_markers` 调用（纯函数，CPU 重复无语义耦合）；
Python 字符串不可变，"共用内存串"无变异风险。

**提案字面形态与既有原则冲突。** "每列零共享中间步骤"若贯彻到源头，意味着
每列各自跑 build_text（三倍渲染成本）或复制三份中间产物——与 spec 修复原则
"三个衍生列同源于 build_text() 单趟输出"（2026-08-22 用户裁决）正面相抵触。
真正可独立的是 build_text **之后**的后处理链，而那部分现状已是各列独立组合，
缺的只是命名函数封装。

## Alternatives considered

**四列独立链重构（原提案）。** 输给触发器纪律：语义零变化（按构造即零 diff），
收益（改列语义时的变更局部性）只在下次真要改某列后处理时才兑现，届时做成本
与现在相同且能带着真实改动验证解耦假设；现在做是纯代码翻动。若触发，方案：
提取 `_col_html/_col_plain/_col_export` 三个纯函数（入参 = build_text 输出），
约 20 行重排，`test_render_one_four_column_differential` 钉零漂 + 全表重渲对账。

**仅做列链命名提取（不改行为的中间态）。** 输给同一理由：无触发器的预防性
重构；且留下"函数已封装=已解耦"的假安心（真解耦要看列语义变更是否局部化）。

**顺带修 spec 漂移（采纳，本提交完成）。** spec 输出段伪码与表格缺
`strip_layout_markers` 步骤（html/plain 两处），系该步骤入码时未同步文档——
本次评估就地修正为与 main.py 一致，不改代码。

## Consequences

- 触发器：下次要改某列后处理语义时，**连带**把该列链提取为命名函数（同一
  提交内完成并验证），届时更新本记录；无外部压力不重排生产管线。
- todo 卡前提描述（"plain 复用 strip 排版标记的结果"）系读 spec 漂移版而来，
  实际代码是重复计算非复用——本记录与 spec 修正一并澄清。

来源: todo/2026-08-22-card-text-independent-columns.md（销项）
