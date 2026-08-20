# 外部参照项目与判例（pika / deepseek-harness）

设计讨论的对照基准：同类问题先看这两个项目怎么处理。
**参照时不只看结论，也要看判例的理由**（如 dsh 删索引的弧线 = 手写→生成→删）。

## deepseek-harness（dsh）

- 路径 `D:\ai\持续研究\deepseek-harness-master`；入口：根 AGENTS.md → 改 packages/ 前必读
  docs/architecture.md；docs/AGENTS.md 是文档分层标准；`.agents/notes/` 为决策记录，
  lifecycle/class 编码在路径（proposed/ implemented/ rejected/ archived/ × class 子目录）。
- 已吸收判例：**生成索引被删除**（2026-07-19 note——merge 热点、重复事实、维护负担）；
  "report only commands run" 透明规范（→ AGENTS.md 写入纪律）。
- **测试文化判例**（2026-08-20 考察，697 个 spec）：`vi.mock`（整模块替换）仅 4%、
  `vi.spyOn`（定点打桩）17%——八成测试跑真实现，靠 capability seams 注入而非 mock；
  造假货时在缝后面放**真的可编程故障服务器**（scriptable-llm-wire-fault-server）而非
  mock 调用点。环境隔离判例（webstorage-ownership note）：环境策略集中在**运行器配置**
  一处，显式拒绝"每测试自 guard"与"setup 里 patch"——per-test 守卫掩盖环境损坏且策略
  重复。"keep tests semantic"（cross-platform note）：在缝上注入，不伸手进内部机制——
  "那是在测 fixture 机器而不是产品契约"；排除最小化，不整文件跳过。hearth-sight 的
  mock 三场景约定（tests-rework 卡前置项）以此为背书。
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
  window 串行化（→ 并行 task 卡 ≤3）、**对抗审查**（2026-08-21 考察 math-research-solve
  cycle-audit-protocol：一次 attempt 只回答一个可证伪问题 + solver/verifier 强制分离
  （不同 hash）+ 三 skeptic 角色含专职反例猎手 → 证据分级纪律 L3 反例检验的背书；
  "未经对抗审查"标注 = 分离的单会话诚实降级。dsh 无同类——其判例集中在测试/文档策略，
  不涉主张认识论）。
