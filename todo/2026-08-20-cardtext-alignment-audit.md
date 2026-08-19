---
type: task
created: 2026-08-20
---
# card_text 逐 builder 语义对齐审计

## 目标

47 个 ported builder 逐个对照 C# 源码（card_text_cs/，debug API 已提供并排源码），
裁决忠实度：ported（忠实）/ simplified（刻意简化，记偏差与理由）/ mismatch（不符）。
已知简化清单先行：type 31 种族泛称、韩语助词/复数取首项、@ 分段截断。

## 判据

builder_coverage.toml 的每个 ported 条目获得忠实度标注（status 细分或 note）；
mismatch 项要么修复（配渲染对照测试）要么降级并记录；产出一条 decision 汇总审计结论。

## 关联

docs/decisions/implemented/architecture/2026-08-20-card-text-port-freshness-gate.md
（registry 演进的自然下一步）；lab 归档 2026-08-20-cardtext-port-regression.zip（对比手法可复用）
