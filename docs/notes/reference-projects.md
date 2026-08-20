# 外部参照项目与判例（pika / deepseek-harness）

设计讨论的对照基准：同类问题先看这两个项目怎么处理。
**参照时不只看结论，也要看判例的理由**（如 dsh 删索引的弧线 = 手写→生成→删）。

## deepseek-harness（dsh）

- 路径 `D:\ai\持续研究\deepseek-harness-master`；入口：根 AGENTS.md → 改 packages/ 前必读
  docs/architecture.md；docs/AGENTS.md 是文档分层标准；`.agents/notes/` 为决策记录，
  lifecycle/class 编码在路径（proposed/ implemented/ rejected/ archived/ × class 子目录）。
- 已吸收判例：**生成索引被删除**（2026-07-19 note——merge 热点、重复事实、维护负担）；
  "report only commands run" 透明规范（→ todo W3 卡 ⑫）。
- 结构对照判例（2026-08-20 记忆退役讨论核实）：dsh 的 implemented notes ≙ 本仓
  `docs/decisions/implemented/`（完成态存档，"卡片死、decision 生"同构）；dsh 的
  `packages/todo` 是**会话级** todo 工具（一个 agent 会话一个列表），并无持久 backlog
  形态——持久意图走 notes 生命周期，dsh/pika 均无"持久任务卡片"先例（本仓 todo 卡片区
  为自创部分，参照无背书，改动需克制）。

## pika_math_learning_toolkit 1.11

- 路径 `D:\ai\持续研究\pika_math_learning_toolkit-1.11`；权威入口：START_HERE.md →
  AGENT_INSTALL.md + package-manifest.json；payload/ 不可改；机器权威在 project.json
  CAS head，研究地图内容承载由 publication harness 校验 hash 新鲜度。
- 已吸收判例：terminology 精义（→ glossary：定义先行/禁别名/改义版本化）、gate 与
  release condition（→ question 卡的卡点/解锁条件）、readback（→ 删卡提交须带判据证据）、
  window 串行化（→ 并行 task 卡 ≤3）。
