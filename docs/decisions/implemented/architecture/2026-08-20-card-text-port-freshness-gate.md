# Decision: card_text 端口新鲜度不变量——覆盖率门禁、消费端三查、基线锚定

Status: implemented

## Problem

管线在 C# 变更时无人值守调用 ccb 直接改 renderer（已废）。去掉它之后留下三个洞：
幂等跳过（"已有本版本行"）会绕过任何端口检查，过期端口行以"完整"退出把错误文本送进
card_image；card_image / regen 手动路径完全无保护，随时可把过期文本永久烙进卡图
（图面文字 = card_text zhCN export 经 AlphaTool cardText 覆盖注入）；card_image 幂等跳过
只比版本号，导出后端口修正重渲文本则旧图滞留。

## Decision

1. **freshness.py 共享不变量**："卡图导出烙入的文本 = 已确认端口的输出"。card_text 管线
   做覆盖率门禁（先于幂等跳过）：card_text_cs 有 C# 差异时，`config/builder_coverage.toml`
   的 `[metadata] ported_for_version/core_hash` 人工确认位匹配则前滚基线放行，否则写
   `pending_changes.toml` 欠账锚点并 fatal fail-closed。基线只在移植确认后前滚——
   杜绝"基线自进 → 下次 diff 为空 → 旧 renderer 静默渲染新数据"。
2. **消费端三查**（card_image 管线步 + regen）：无 pending 差异、card_text 有当前版本行、
   state.toml `text_revision`（zhCN export 指纹 md5）与当前一致；版本匹配指纹不匹配 =
   导出后文本变过，必须重导。
3. **registry**：48 type 逐个 status（ported/fallback/unsupported）；47=UNIVERSAL
   unsupported（DSL 引擎 2000+ 行仅 1 卡，2026-08 拍板，BUILDERS 映射 build_default 回退，
   reopen 条件已记 note）。
4. ccb 时代遗留全删：_codegen.py、renderer 保护性 git、HTML 报告（_report.py/
   模板/webbrowser.open）、BUILDER_TYPES.md；PROMPT.md 升格 docs 移植协议
   porting-guide.md。

## Alternatives considered

**管线顺序保证（card_text 先跑成功即可）。** 顺序救不了跳过路径与手动路径；信任锚必须在
动作发生点校验（pika fresh-check），不是靠上游传来。

**基线观察到变化即前滚。** 正是旧静默降级的根源——基线必须锚定"已移植确认"而非"已见过"。

**export_text 变化降级为报告信号（不触发重渲）。** 被事实推翻：entries 的 cardText 覆盖把
zhCN export 烙进图面，端口变化=图面文字变化，export_text 维度是承重墙（保留）。

## Consequences

renderer 归入根仓库正常提交；36.2.2 起管线内零 agent；欠账从"静默降级"变为"显式 fatal +
机器可读锚点"。基线里 test_card_text.py 的收集错误（import 未实现的 count_source_files）
随本次实现修复，24 个预写测试复活全绿。
约束: registry 的人工确认位是唯一放行钥匙——忘记更新则每版 fatal（宁扰勿错）。
