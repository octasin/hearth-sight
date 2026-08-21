# Decision: distill-queue 第四批——Power.log 入笔记，衍生两个转查

Status: implemented

## Problem

第四批（Power.log 组 + 杂项）裁决收口。Power.log 可验性在预筛中翻盘：本机
游戏 Logs/ 存有新鲜样本，"佐证立不起来"的预判不成立。

## Decision

- **① Power.log 格式与信息边界（两篇合并）→ 新笔记 power-log.md**：双前缀/
  动作类型/STEP 流转/BG tag 词汇/能还原-不能还原边界/战斗机械追踪要点
  （复生陷阱=同 EntityID 状态重置、圣盾实际消耗、亡语衍生物判别）。活体
  验证：2026-08-21 本机样本 348,295 行、双前缀 132,548/132,837、BG 标记
  46 次。**阵容强度可算性分层段保留**——用户有意向未排期，不立 todo 卡
  （六周保鲜必死），笔记带日期定位注作 groundwork。
- **② Game TSV 字面量转义 → game-strings.md 补一段**：`\n`/`\t` 是字面量
  两字符、C# 加载层 DecodeWhitespaces、Python strings.py 已镜像、dbf 不涉及。
  修复史判例不吸（代码自明）。
- **③ 衍生发现 MultiAltText 双机制 → todo 卡**：C# EntityDef 静态路径走
  GameState 判定（null 恒 0），tag 955 属运行时 Entity 路径，Python type
  28/33 用 955 选段——移植忠实度疑点，用户确认无印象值得调查（判据=oracle
  diff 全量挂卡 + coverage fidelity 落档）。

## Alternatives considered

**① 可算性分析段按政策剔除（设计思路）。** 否决（用户裁决）：它是阵容强度
分析功能的可行性研究，保留为笔记章节而非 todo 卡——分析是结论不腐化，腐化
的会是卡片。

**死因清单 4 篇。** tags260724（lab 源文件消失+生产线退役）、timewarped_news
（链接集腐化最快）、ccb CLI（agent 工具史）、bg_trigger_animation（tags_by_id
退役无落点）。

## Consequences

reference 层接近清底：剩 stale 工具史/已被新架构取代类若干，预计下批死因
清单一次收尾。Power.log 笔记为未来分析功能提供了从格式到可算性的完整
groundwork——预筛阶段的"活体验证"应成为此类外部研究候选的标准动作（本批
从死 Candidate 翻成最强采纳）。

来源: _import/distill-queue.md 第四批三行 + 死因清单；政策链见
2026-08-21-memory-harvest-scope.md
