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

oracle 已升格（decisions/implemented/process/2026-08-21-card-text-oracle-promote.md）：
审计方式 = `scripts/compare_oracle.py` 三分类 diff 报告（一致/已裁决注册表/待裁决），
v322 全量待裁决仅 84 条（0.017%）——本卡剩余工作 = 84 条零散族逐族裁决（15/19/20/23/28/30
各 ~13 条 + `${0}`/`$@`/`#{N}` 标记-花括线族 + deDE `|N` 规则）+ builder_coverage 逐条
忠实度标注；大族裁决（31/9/18/24/32/36/41/43/13/47/占位符/语言规则）已完成入注册表
（scripts/compare_oracle.py ADJUDICATED，2026-08-21 用户逐条拍板）
