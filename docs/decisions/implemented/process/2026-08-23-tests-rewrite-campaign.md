# Decision: tests 套件重写战役——mock 三场景约定与意图源标注

Status: implemented

## Problem

1272 条测试几乎全为 agent 批量所写，与用户真实意图的对应未经核验——search hop 三条
"编码从未存在的意图"（2026-08-20 hermetic decision）是标本。用户拍板整体重写：时间盒
2026-08-23~24 专攻，存量隔离、以 specs/decisions 为意图源逐文件重写。但重写仍由
agent 批量执行——不立风格规则，只会产出第二代同病测试。

## Decision

两条重写风格规则（dsh 测试文化判例背书：vi.mock 仅 4%、spyOn 17%，八成测试跑真实现
靠 capability seams 注入）：

1. **mock 三场景**：交互模拟（"谁调了谁"断言）用 unittest.mock；套件级环境钉扎用
   conftest autouse fixture；新代码不用 monkeypatch（dsh 环境隔离判例：策略集中在
   运行器一处，显式拒绝 per-test guard 与 setup 里 patch）。
2. **意图源标注**：每个测试文件 docstring 标注意图源（spec/decision 路径）。无源即
   嫌疑——对"agent 编码从未存在的意图"病理的结构性防御，后续审计的抓手。

战役机制：存量副本隔离于 `docs/_import/legacy-tests/`（git-ignore 区 + pytest
norecursedirs 双保险），永久档案锚是 git 提交 `ef54802`（1272 passed 基线）。逐文件
工作流：读意图源 → 写新文件（带标注）→ 与 legacy 对照分类（行为一致/实现细节/空洞/
hop 型 + mock"测真路径还是测 mock"判定）→ 全量绿 → 换入。台账
`docs/_import/legacy-tests/LEDGER.md`（54 文件普查，取代原 60-80 条抽样方案），战役
末按证据分级蒸馏成报告。

**批次复核**（2026-08-23 用户裁决接入，pika solver/verifier 分离落到批次粒度）：每批次
完成后由独立 subagent 复核——意图忠实度对照 spec、台账分类核对、风格规则、突变验证
关键行为（临时改被测源码确认相关测试变红再还原）——**认可后批次才算通过**；已提交批次
追溯同等复核。复核判决记入台账。运营注记：复核 subagent 会话可能静默死亡（无完成
通知、产物丢失）且在被测 src 遗留未还原突变——善后协议 = git status 核 src 残留 →
还原 → 重开复核。

## Alternatives considered

**分层抽样审计（60-80 条）先行，报告驱动定点重构。** 用户时间盒拍板后被取代：逐文件
重写本来就要读旧文件，普查与抽样同功夫、多信息；审计从"路径选择"降格为重写的副产品。

**大爆炸整体重写（先删后写）。** 有裸奔回归窗口；逐文件换入让套件全程保持绿、信号不断。

**仅依赖 git 历史对照、不落物理副本。** 副本是两天内并排读 + 可跑的工作便利，git 锚
是永久档案，二者互补；副本蒸馏完即删（dsh 生成索引判例：重复事实是维护负担）。

## Consequences

回归判据 = 每次换入后全量 pytest 绿；AGENTS.md 测试基线行战役末按实际数字刷新。
mock 三场景不溯及存量（重写到哪里生效到哪里）。约束: 台账蒸馏成报告时 L1 判定须引
文件:行，L3 推断须过反例检验（证据分级纪律）。
