# Decision: project 回填第四批（P4）——全量聚类推进，project 层清零

Status: implemented

## Problem

P3 后余量 131 篇、横跨十余主题。逐篇上桌成本不可行——用户裁决改为
**先聚类、一类一议**。

## Decision

**聚类方法论**：131 篇按主题分九族；每族"现状核对 → 上桌（活核 +
死区清单）→ 用户逐条裁决 → 落地收族"。执行序：死区速裁（自声明
过时/重定向/SUPERSEDED 13 篇三重核对处死）→ tag 标注语义（10）→
版本历史统计（5）→ PG 恢复基建（14）→ card_detail/record（9）→
BG 表格视图（19）→ card_image/工具链（13）→ 前端/编辑器/色彩（15）
→ 流程治理测试（33，含 search 收尾）。

**产出**（提交 bdc648a..本提交前序）：

- decision ×6：tag-annotation-semantics（ignored+UNKNOWN）、
  tag-code-refs-split、game-tag-intenum、card-snapshot-archive、
  bdd-removal（主因用户一手：不习惯格式不看——前提对唯一读者失效）、
  library-adoption（比例判准）
- spec 新建 1：table_views（18 篇 BG 设计坐其上的无档机制）；
  补丁 15+ 处（列选择准则/模块分层/数据驱动色板/排序唯一性/缓存方案/
  F2/WebP/CDN/autocomplete/version_id 回退/tiebreaker 等）
- pg-pitfalls +3 段：tag_stats 物化两次实测（复测揭示 PG 18 skip scan
  机制——倍率随环境浮动，必要性锚绝对延迟）、三性能杀手、PL/pgSQL
  黑盒
- P1 时间线修正：7-12 管线物化→7-13 VIEW 直译前史（git 锚 e64e36f），
  总档"7-26"日期失真
- todo ×3：locale_text 双引号陷阱消除论证、compare 不变桶、种族池
  字段设计重审；tag 1724 否定性结论入 toml description
- 生产修复 1：搜索 keyword/ref_keywords 条件（P2 延续，本批收尾
  成因精确化——正确知识的载体迁移丢失）

**方法论增量（判例）**：①用户记忆核实是回填增值面（pg dump→COPY
CSV 时序校正、tag_cards→badge 归属、ECharts 不认 oklab/oklch 域
边界——三例皆用户口述触发实证）②AI 审查结论须过数据关（tag
215/192"scalar 标注错误"被玛里苟斯 192=1 证伪——dbf 存旗标）③外部
事实不亲验不入档（OKLab 年份错误经检索修正：2020 非 2021）④grep
零命中≠系统死，先查更名血脉（card_registry 误杀判例，P2 已录）。

## Alternatives considered

**逐篇上桌。** 131 篇轮次不可行；聚类后死区族可整批处死，讨论密度
集中在真裁决。

**按剩余目录分批（project/ vs 根散篇）。** 目录是物理布局非主题——
同名文件双居两处（四对）徒增消歧成本；主题族直取语义。

## Consequences

project 层 150 篇（子目录 90 + 根 project_* 52 + 无前缀 8）全部
处置完毕；reference 层此前已清底。冷冻区终态仅剩政策冻结层：feedback
199（AI 自述协作规则，不作规则源）+ user 2 + MEMORY.md（记忆索引，
处置随收割终局）+ notes/tags/（tags_by_id 时代产物）。收割工程自
2026-08-21 冷冻起历时两天，415 篇全部裁决有档。

来源: docs/_import/distill-queue.md P4 各行（完整裁决记录）
