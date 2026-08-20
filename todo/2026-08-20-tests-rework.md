---
type: question
created: 2026-08-20
---
# tests 重构路径：隔离区整体重写 vs 审计驱动渐进

## 问题

1206 条 tests 几乎全为 agent 所写、用户很少读，与用户真实意图的对应未经核验
（hop 三条"编码从未存在的意图"即标本，⑪ decision 存档）；已确定会出现某种程度的重构。
两案：a) 现有 tests 拷入隔离区，以 specs/decisions 为意图源整体重写；b) 分层抽样审计
（60-80 条对照邻近 spec/decision 归类：行为一致/实现细节/空洞/hop 型，含 27 个 mock
文件"测真路径还是测 mock"判定）→ 报告驱动定点重构。

## 卡点

两案成本/风险未定：a 丢弃存量行为覆盖的回归风险大，且重写依据（specs 覆盖度）本身待
W3 ⑧新鲜度检验；b 抽样代表性未验证（可先跑 20 条试点校准）。
前置项：mock 三场景约定（交互模拟 unittest.mock 保持主流 / 套件级不变量 conftest
autouse / monkeypatch 新代码不用——pytest 9 已删 .dict，dsh 判例背书）无论哪案都应
先行落定为重写风格基线。

## 解锁条件

20 条试点审计跑完看报告形态 + specs 覆盖现状摸底（可复用 ⑧ 的前置数据）；
或用户直接拍板路径。

## 关联

docs/specs/（重写意图源）；docs/decisions/implemented/process/2026-08-20-spec-code-freshness-report.md
（原余项 ⑧，余项卡已完成即删——46570b9）；
docs/decisions/implemented/process/2026-08-20-search-hop-tests-hermetic.md（hop 型现场）
