# Decision: BDD 体系移除——"给人看"的前提对唯一读者失效

Status: implemented

## Problem

项目曾并行两套 BDD：spec BDD（specs/**/spec.bdd.md，自定义中文
Markdown 格式，定位"给人看的设计文档"）与 test BDD（pytest-bdd，
仅 full_cs 一个模块在用）。两套都需要人维护，价值存疑。

## Decision

**全部删除**（2026-07-15，11 个 .bdd.md + pytest-bdd 机制 + 引用清理），
specs 回归普通 `.md`。

根因（用户一手，2026-08-22 补述）：**不习惯 BDD 格式，基本不看
bdd.md**——"给人看"的设计前提对唯一的读者（项目主人）失效，文档
存在但无人消费。审计证据佐证：**3 条 spec BDD 已腐烂、0 条 BDD↔test
重叠**——既腐化又无独立测试覆盖，双输。

## Alternatives considered

**保留双系统。** 前提失效（见 Decision），维护成本全损。

**仅删 spec BDD，留 pytest-bdd。** 仅一个模块在用，机制成本高于覆盖，
且 Gherkin 场景与 step definitions 的维护负担已被普通 pytest 证明
可完全替代。

## Consequences

防重犯：当"活的规格文档"式诱惑再临（BDD 复辟、storybook 类工具），
先问**谁会真的读它**——读者不存在或格式不合其习惯，文档必然腐烂。
测试与规格的家分别是 pytest 与 specs/*.md。

来源: _import/claude-memory/project_bdd_testing_architecture.md
（2026-08-22 回填，P4-⑨①；主因系用户当轮口述，审计证据为记忆原载）
