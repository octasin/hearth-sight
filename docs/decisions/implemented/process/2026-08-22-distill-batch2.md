# Decision: distill-queue 第二批——3 条裁决 + 腐化入 glossary

Status: implemented

## Problem

第二批按上桌规则（预筛处死、认知陈述开场、问您前置、逐条深聊）执行 3 条
候选，需收口；会话中用户对"腐化"术语的追问暴露该承重概念在 glossary 被引用
却未定义。

## Decision

- **① 损坏判别工具箱 → 采纳**（pg-pitfalls「表损坏 vs 索引损坏」节）：COUNT
  探针判别 + REINDEX/zero_damaged_pages 分级。REINDEX 经本批考古升级为 L1
  （`src/infra/pg.py` `verify_integrity()` 已 amcheck+自动 REINDEX 制度化）；
  自愈观察/zero_damaged_pages 实战使用**用户已不复记忆**，笔记显式标注
  "未实证备用，勿当实战经验引用"。
- **② keyword_text 数据边界 → 采纳**（新笔记 keyword-text-boundaries.md）：
  用户定式——**可腐化快照带日期+炉石版本入档、显式声明腐化预期、用途=规模
  估计**；识别方法（永不过时）与快照（会腐）两段式。快照对照产出观察：缺
  翻译 7 tag 与 7 月零变化（滞后属"拖着不补"型非"逐版追平"型）。
- **③ card_race 2522/2523 例外 → 否决**（关联度不足）：归因系机器自推
  （用户澄清非其观点）；映射走 PG CARD_RACE 表不依赖第二种族连续性；40 条
  族标注已活在 config/tag_registry.toml 无需转述。
- **腐化（decay）入 glossary**：定义=现状句断言随所指漂移失真且不自带失效
  信号；对策三级（门禁同步/腐化可见/禁装）。核心分野由用户追问逼出：**记述
  不腐（当时为何这么裁），效力会腐（今天仍适用）**——效力腐化的对抗是反转
  新开条、rejected 存留判据、`约束:` 点名前提，而非改写记述。

## Alternatives considered

**③ 记现象不记归因。** 否决：连现象也不值得记——无操作后果的观察 trivia，
registry 自文档已覆盖其全部可行动部分。

**快照只记识别方法不记清单。** 否决（用户裁决）：清单虽会腐化但支撑规模
估计（多少量级、滞后是否愈合），腐化预期显式声明即可。

## Consequences

上桌规则首轮全流程验证：预筛处死 4 类死因（含 web_shutdown 前提已死——
"无连接池"论证被 7 月连接池上线无声击穿，成为腐化词条的现成判例）；
"问您前置"三条全部命中（7-25 记不清/快照记法/归因出处）——用户第一轮
即供给裁决关键输入。账面新增"结论当轮落账"纪律（判例：首批 #2 挂待裁决
到次日被用户抓出）。

来源: _import/distill-queue.md 第二批三行；政策链见
decisions/implemented/process/2026-08-21-memory-harvest-scope.md 与
2026-08-22-distill-batch1.md
