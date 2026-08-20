# Decision: agent 私有记忆退役（harness 记忆关闭，存量迁移入正位）

Status: implemented

## Problem

agent harness 自带跨会话私有记忆（自动加载、不进 git、用户不可审、随工作区路径走），
与本仓既有三层记忆通道（根 AGENTS.md / docs 树 / 用户级 ~/.zcode/AGENTS.md）构成冗余的
第四通道。harness 记忆指令永远在场，而仓库规则多按需加载——习惯性写入瞬间私有通道必胜
（2026-08-20 实录：教训先写进私有记忆、glossary 与权限矩阵核对被漏，均靠用户反问暴露）。
本仓历史即"消灭第四通道"的历史：ccb 退役、hsdata-output 因 PG 唯一权威删除、~/.claude
记忆收割蒸馏后弃用——最后一条是同一逻辑的上一次执行。

## Decision

用户在配置层关闭 harness 记忆功能（机制消除，不用优先序规则对抗习惯）。存量五条迁移：
pika/dsh 判例 → `docs/notes/reference-projects.md`；协作风格 → `~/.zcode/AGENTS.md`
（用户级）；W3 治理待办 → `todo/2026-08-20-w3-governance-package.md`（question 卡）；
tmp_output 事实（gitignore + todo-html-view decision 已载）与六点接线清单（随落地包进
docs）不留私有副本。今后 agent 的观察与教训一律以**用户可见的提案形态**入仓
（decision/note 草稿或卡片），不存在私有状态。

## Alternatives considered

**AGENTS.md 加记忆优先序一行。** 纪律对抗习惯：两通道同等在场，公平对抗仍会输，
且多一条永远要维护的规则。

**保留通道、只准写指针。** 仍有不可审、无版本的状态；双家必漂移（glossary 禁同义别名的
同款病灶）。

**裸关不迁移。** 协作风格与参照判例丢失，每个会话从摩擦重学。

## Consequences

记忆系统收敛为仓库单一权威；教训入档必经用户可见通道，摩擦即治理。
不适用范围: 若未来出现确需 agent 私有状态的工作流（如跨项目偏好自积累），
可重开 harness 记忆并复用本次"迁移→关闭→decision 入档"判例。
约束: 开关在用户侧配置，agent 无法感知其状态，重开时须由用户宣告。
