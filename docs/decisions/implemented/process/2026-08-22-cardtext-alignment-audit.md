# Decision: card_text 逐 builder 语义对齐审计收口——oracle diff 全量，待裁决归零

Status: implemented

## Problem

47 个 ported builder 的忠实度从未系统裁决（todo/2026-08-20 审计卡）：port 与 C# 的
差异混着"刻意简化"与"真缺陷"，无清单无理由。审计卡原判据是人读 5,379 行反编译源码
逐个对照——oracle 落地后此方式作废。

## Decision

审计以 oracle diff 执行（scripts/compare_oracle.py，v322 全量 499,982 对比），
**收口态：一致 486k+ / 已裁决 13,8xx（注册表 17 规则）/ 待裁决 0**。裁决账目：

- **忠实（fidelity=ported）**：33 个 type 与 C# 静态语义一致（含全局族命中者）
- **刻意简化（fidelity=simplified，15 type 标注入 builder_coverage.toml）**：
  31 种族泛称（服务端替换占位）、9/12/15/18/19/20/23/24/30/32 Entity 模拟族
  （C# 静态留 {N}，port 填显示值）、36/41 泛称、43 恒用 DEFAULT herald
- **修复的真缺陷（3 起）**：type 13 双份升级条件（截断缺失）、$$ 双标记只剥一个、
  占位符括号翻倍（jaJP 模板自带「」再包一层——修复为"恰好一层"，含 <b> 夹标签变体）
- **数据侧 bug 原样露出（用户裁决 2026-08-22，不擦屁股）**：deDE 空格 `|4 (`、
  `${0}` 标记花括线残缺、jaJP `$合計5` 标记前置词——port 保留字面，C# 静默吞
- 逐条标注进 config/builder_coverage.toml `fidelity` 字段（loader 只验 status，
  新字段安全）；全局族（语言规则取首项/排版标记三输出分叉）记头注不逐条重复

## Alternatives considered

**按审计卡原案人读源码对照。** oracle 已机械产出差异证据，人读既不可持续又已被
证明易错（标记语义考古 4 结论 3 纠错判例）——人的角色收缩为裁决。

**把 simplified 全部升格为 ported（向 C# 看齐）。** 违反"参照计算非真值"定性：
server-mediated 族与 Entity-only 族的 C# 静态输出本就不等于显示真值。

## Consequences

对齐审计卡关闭（判据全达成：逐条标注/修复带测试/汇总 decision）；后续每版审计 =
compare 巡检看增量（工具 spec 双轨节奏节）。enUS 复数 171 条 reopen 条件不变。
约束: fidelity 注释是 36.2.2 时点结论——C# 变更触发移植时对应 type 的 fidelity
须随移植重验（freshness gate fatal 即提示）。
