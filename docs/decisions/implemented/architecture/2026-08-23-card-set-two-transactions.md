# Decision: card_asset_data 与 card_set 拆两表两事务，一致性靠提交后计数对账

Status: implemented

## Problem

card_asset_data 的 step_write 原把两表写入（含分区 DDL）放在**一个事务**里一次 commit。
用户的设计意图是"一表一事务"（全管线其余 step 均如此：一步一表一 commit，card_tag 即活例
——独立 step 独立事务，由 card_snapshot 的检查补位）。单事务双表是该模式的孤例，且用户
从未落文此耦合——docs 全树无任何事务边界声明，属于文档洞上的代码既成事实（战役普查
card_snapshot spec↔code 分歧时挖出，调查链见 todo 卡 2026-08-23-tests-rewrite-campaign 台账）。

## Decision

step_write 拆两段独立事务：先 commit card_asset_data（含分区），再 commit card_set
（含分区），各自失败独立 rollback + raise。第二个事务提交后**计数对账**：两表同版本
实存行数各自等于构造行数（1:1 构造，传递即两表相等），不等 → tracker.error（尾部
summary 以退出码 2 暴露，不炸管线）。两 commit 之间的崩溃窗口（cad 满而 set 空）由
既有幂等自愈层兜底：step_check_complete 检出该状态即重导（该层有 spec 背书，
card_asset_data/spec.md 步骤 10）。

## Alternatives considered

**保持单事务（原子出生）。** 被用户归谬否决：若"两表同事务合理"，card_tag 拉进来三表
更合理——答不出分界线的耦合是任意的，任意耦合会长成巨事务。且一致性本可由验证获得
（第二个事务后一样可对账），事务原子性在此买不到额外的东西。agent 曾以"原子性白拿"
推荐此案，混淆了免费与正确。

**一致性交由下游（card_snapshot 的 fatal 检查）。** 把生产者自己的丢行错误推给消费者
发现，延迟一个 step 且信号形态更粗（零行才触发，部分丢行不可见）。

## Consequences

一致性不变量从"事务内隐式"升为"提交后显式检查"，error 消息自带数据指纹（两表实存/
构造四个数字）；崩溃窗口成为被自愈层覆盖的**设计内状态**而非"不可能发生"。
约束: 对账只查行数相等，不校验内容（内容级对账属 recover/verify 职责）。
