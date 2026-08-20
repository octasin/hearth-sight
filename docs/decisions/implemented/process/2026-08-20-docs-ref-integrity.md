# Decision: docs 引用完整性——存在性门禁扩面 + docs↔code 过时嫌疑报告（不做依赖声明）

Status: implemented

## Problem

知识网络的增删缺依赖链条（用户 2026-08-20 上探）：doc↔doc 内部与 doc↔code 两面，
直接引用可机检、间接语义依赖"不好管"。盘点后一半真空一半有意弃权（不建索引有
dsh 判例背书）：真空在两处——直接引用存在性检查只盖 todo 卡（AGENTS.md 测试
基线行同日烂两次的实录）；doc↔code 时间耦合只盖 pipeline specs 目录配对
（check_spec_freshness），其余 docs 面无反向清单。

## Decision

用户拍板形态 (a)（断链可检测 + 反向清单可列），不做 (b) 显式依赖声明。两机制：

1. **check_live_doc_refs 存在性门禁**：活表面白名单（根/docs AGENTS.md、glossary、
   todo/README.md、lab/AGENTS.md、docs/specs/**）点名仓内路径必须存在。notes/
   decisions 豁免——扩面实测其死链全为合法引用（notes 15 条 = 炉石拆包 lua 的
   外部 src/ + 已删 lab 脚本历史陈述；decisions 12 条 = 改名前旧路径叙述）；
   运行期按需产物（config/pending_changes.toml）豁免表。
2. **report_doc_code_staleness 过时嫌疑报告（非门禁）**：docs 点名 src//tools/
   且被点名代码最后提交晚于该文档即列出——语义正确性不可判定，时间耦合是可机判
   代理（pika 承诺哈希推广）；覆盖非配对 specs（infra/web 等）+ notes/decisions，
   即"改了 X 谁在引用 X"的反向清单。

首跑战果：specs 13 处陈旧引用清零（tokens.css→shared/、injector/enum_extractor
分目录、src/pipeline.py 拆包、alphatool/codegen 文档迁址、lab 原型死链）；其中
connection_monitor spec 整篇描述从未落地的代码（文件从未进过 git），删除并落
rejected 记录保"不作"理由。

## Alternatives considered

**显式依赖声明（文档头写"本文依赖 X"，X 变更时机械找受影响者）。** dsh 生成索引
被删判例（merge 热点/重复事实/维护负担）直接适用；被推翻→继任的交叉引用（正向
标记）已是现行答案。用户拍板否决，不重趟。

**notes/decisions 一并强查存在性。** 扩面实测否决：两者的死链是合法历史陈述与
外部世界路径，强查即误伤档案文献——活/档案边界是本检查的核心，不是缺陷。

**报告升格为门禁。** cf0427e 判例：强制会逼出 touch-doc 空提交；时间耦合只是
嫌疑不是结论。

## Consequences

活表面扩面的成本 = 每面一次误报审计（首跑实测完成）；spec"一律现在时"从规则
文本获得机制背书；报告不阻断提交，只给反向清单。间接语义依赖仍靠既有约定组
（同一提交更新/推翻原地更新/交叉引用/收官对账）。
约束: git 时间耦合只看已提交部分；无根目录前缀的裸文件名（如 pg-pitfalls.md）
不查——已知盲区，接受。
