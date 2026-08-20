---
type: question
created: 2026-08-20
---
# W3 卡治理落地包（索引卡/JIT 拆卡 + 接线清单等九项）待拍板

## 问题

2026-08-20 W3 余项卡治理讨论定方向、待逐项拍板：

- **攻坚序**：⑪+⑦ 基线卫生先行（⑪ 三条 hop 失败根因同一——"跳转标签未找到: 英雄技能牌"，
  属标签数据依赖非 parser bug，修前先查测试数据来源）→ ③④⑤⑥ card_image 快赢簇 →
  ②⑧ → 大件殿后 ⑨⑩ + ①（① 建议拆两步：build.py+MANIFEST 基建先行、render.py 切
  bin/alphatool/ 殿后）；⑫ 零代码穿插。
- **待拍板九项**：①W3 卡索引化 + 开 ⑪⑦ 子卡；②todo/README 纪律区加批次卡用法条；
  ③question 卡"长寿命 backlog 正位"（卡点=托孤事件仅一起，解锁=索引卡跑完一轮或第二起）；
  ④todo 批次卡约定 process decision；⑤glossary"卡片"词条扩义核对（索引卡/子卡/按簇拆卡）；
  ⑥docs/AGENTS.md 权限矩阵核对；⑦六点接线清单（README/decision/glossary/矩阵/门禁/生成视图）
  进 docs + verify_repo 尾行提醒；⑧artifacts/tmp_output 边界判据入根 AGENTS.md 区域表；
  ⑨迁移计划 W3.10（可选去重）补列或明确不做。

## 卡点

需用户对九项逐项拍板或调整；TODO 本体不改设计（触发器：第二个同款 workaround 的 program /
同一卡续命两次以上 / 面板拥挤到需分组）。

## 解锁条件

用户对九项逐项批准或给出调整；⑪ 先完成 hop 测试数据来源诊断（PG 还是 tag_registry）定修法。

## 关联

todo/2026-08-20-w3-remainder.md（余项清单本体）；
docs/decisions/implemented/process/2026-08-20-agent-private-memory-retired.md（本包来源讨论的存档侧）；
docs/notes/reference-projects.md（dsh/pika 无持久任务卡片先例的判例）
