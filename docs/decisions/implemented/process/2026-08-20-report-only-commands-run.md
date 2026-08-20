# Decision: AGENTS.md 增补汇报透明规范（W3 ⑫）

Status: implemented

## Problem

agent 汇报转述基线/状态而未亲验时，读者无法区分"实测"与"引用记忆"。本仓已发生两次实例：
AGENTS.md 基线行长期记载"3 条 hop 失败 + card_text 收集错误"而实测早已全绿（⑪ 时核实消亡）；
收尾对账又逮到基线数字停在 1206（实际 1216）。转述性漂移靠人眼对账兜底，成本高且滞后。

## Decision

AGENTS.md 写入纪律增补一条：**汇报只列实际跑过的命令与结果，不转述未亲验的基线/状态；
引用历史结论须注明出处（decision/commit）**。吸收 dsh "report only commands run"
（判例背景见 docs/notes/reference-projects.md）。AGENTS.md 是 agent 每会话自动加载层，
规范落此处即永远在场（见记忆退役 decision 的"在场者赢"论证）。

## Alternatives considered

**不写规则，靠默认习惯。** 两次漂移均由默认习惯产生；习惯性转述与实测在汇报文本里无法区分。

**逐条要求附命令输出。** 噪音过大——规范只要求"实测与转述可区分"，不是"处处贴日志"；
出处标注已足够回溯。

## Consequences

基线/状态类陈述默认可追溯到本会话实际输出或具名出处。约束: 规范约束的是汇报文本，
不改变测试/门禁本身的运行；与 verify 门禁互补而非替代。
