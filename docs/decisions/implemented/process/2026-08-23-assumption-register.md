# Decision: 假设登记册与游戏验证回路——防"不可达判断"腐化

Status: implemented

## Problem

管线里大量分支的"不可达"判定仰赖**外部世界假设**（炉石程序员的命名约定如
CARD_SET_TIMING 的 post_*/pre_*、反编译快照的语义如 EntityDef 真值表）。这些判断今天
成立，炉石换策略时 silently 失效，且失效瞬间没有任何东西通知我们——战役普查挖出的
card_snapshot card_set 分歧（spec 称 fatal、代码 warn、legacy 未测故从未暴露）与
历史案 v41/45/47 全 NULL set_id 即此类。我们防的不是"存在不可达路径"，而是
**我们对不可达的判断本身会腐烂**。

## Decision

三件套（docs/notes/game-assumptions.md 为载体）：

1. **假设登记册**：每条外部假设登记其守卫点、断裂信号查询（SQL）、严重等级、验证方式；
2. **严重等级 rubric**：两轴定档——信号形态（可见地缺 vs 静默地错）× 修复通道（有 vs 无）。
   可见缺+可修复 → warn+录入+继续；可见缺+无修复 → error+停局部；**静默错+无运行时信号
   → 运行时无解，版本更新时重审计**（"直接停下排查"以察觉为前提，对无信号的假设是空话）；
3. **游戏验证回路**（solver/verifier 分离的实体化）：agent（solver）按断裂信号查询产出
   嫌疑清单 → 用户拿清单进游戏（verifier，游戏是唯一 oracle）实测"是否真的不可达、
   游戏怎么处理" → 结论一事一文回填 notes；游戏的处理方式即应复刻的规则，反例不止证伪
   还送答案。

断裂信号查询暂为登记册内手工 SQL；版本更新（管线全量重跑）是回路的标准触发时刻。

## Alternatives considered

**运行时全 fatal（假设断裂即停）。** 对可检测断裂过度（可修复的缺档不值得炸管线，
档案哲学是尽量留档）；对不可检测断裂是假安慰（无信号的静默错根本走不到分支）。

**只建登记册不设回路。** 没有游戏实测的登记册是文档练习——假设的最终裁决权在 oracle，
solver 自查自证等于没验（pika solver/verifier 强制分离的本地化理由）。

## Consequences

每版本更新时多一个手工动作（跑断裂信号查询 + 必要时进游戏核对）；agent 侧零新机制——
登记册是 notes 一篇文，查询是手工 SQL，重复执行三次以上的查询才升 scripts/（治理动作
可执行化判例）。首版登记三条：CARD_SET_TIMING 约定（warn）、tag 真值表（重审计）、
CARD_TAG 引用域（error 停局部）。约束: rubric 只裁"游戏语义类"假设；内部不变量走
提交后对账（decision 2026-08-23-card-set-two-transactions），不走游戏回路。
