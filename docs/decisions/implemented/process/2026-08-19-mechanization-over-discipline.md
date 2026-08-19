# Decision: 机制优先于纪律——每条纪律是待机制化的候选

Status: implemented

## Problem

散文纪律在本项目历史中存活率 0%：knowledge 写入规则、lab 三层、_card_image 安全副本（文档在
目录从未建）、specs same-commit、TODO 更新——全部腐化。反例是 ~/.claude 记忆层零纪律最繁荣。
AI 的纪律失败模式不是遗忘（每次会话重读规则）而是：结构和工作流不符、合规路径更贵、无拦截。

## Decision

原则：机制 > 结构 > 纪律。凡规则尽量做成"违规即提交失败"的门禁（decisions 骨架、docs/notes/lab
卫生、specs 覆盖率、入口行数预算、TODO 卡片机制、pre-commit 全拦截）。机制化不了的目标从
"不腐"降级为"腐化可见、可恢复"（新鲜度报告、归档、_import 冷冻）。规则文本降级为给机制的
"为什么"提供上下文，保持短。

## Alternatives considered

**信任纪律。** 历史证伪。

**pika 式全状态机。** 那是为"单一目标、错误不可容忍"付的重量；单人项目付不起，且大部分场景
fail-closed 用"停下问"即可替代。

**仅 CI 门禁、无本地钩子。** 单人无 CI 流程；忘了跑等于没有——钩子才拦得住。

## Consequences

纯纪律区收缩到语义判断（非平凡阈值、Alternatives 实质性、spec 真实性），接受其漂移但让漂移
廉价可见。问"这条纪律还有多久能变成机制"成为设计习惯。
