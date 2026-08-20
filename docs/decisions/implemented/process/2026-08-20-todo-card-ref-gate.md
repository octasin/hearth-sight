# Decision: todo 活卡引用可解析门禁（verify_repo）

Status: implemented

## Problem

卡片断链病灶族三起成模式（2026-08-20）：创建即断链 ×2（tests-rework 卡"判例背书"
指向从未存在的家、park 话题指向对话，见 5b00af8 漏记诊断）+ 完成即删断链 ×1
（w3-governance 与 tests-rework 两卡引用已完成即删的 w3-remainder 余项卡，
删卡提交未连带清理引用方）。卡片生命周期动作（建/删）从不检查引用方；既有兜底是
人肉收官对账，两次审计皆用户触发，有滚动窗口风险。参照判例：dsh/pika 无持久
任务卡片先例（reference-projects.md），本仓卡片区为自创部分，完整性需自守。

## Decision

verify_repo.py 新增 check_todo_card_refs：todo 活卡正文匹配锚定根目录
（todo|docs|sql|scripts|src|tests|tools|config|run|lab）的仓内路径 token，必须在
磁盘存在，否则 FAIL。只查活卡——decisions/notes 引用已删卡片是合法历史陈述
（**活文档链接必须活，档案允许引用已死对象**）；artifacts/backups 不锚定
（历史证据引用允许死）；URL 不查。效果：删被引用卡的提交因引用卡死链当场失败，
"删卡+清理引用方"被机制压进同一提交；创建即断链在下一次提交前即暴露。

## Alternatives considered

**删卡时反查引用（程序性纪律）。** 依赖删卡会话记得做——5b00af8 已定性人肉审计
有滚动窗口风险；且断链也可在创建时产生，只守删除侧覆盖不全。被
mechanization-over-discipline 判例（能脚本判的先脚本判）直接否决。

**全仓 markdown 链接检查。** decisions/notes 引用已删文件是合法历史陈述，全查
误伤档案文献；"活文档与档案分开"正是本检查的边界核心，不是缺陷。

**卡片依赖图/拓扑系统。** 卡片拓扑（索引卡/批次卡）本身还在治理包卡待拍板，
先上结构本末倒置；路径存在性检查与拓扑无关，已覆盖已知三起病灶。

## Consequences

门禁首跑即抓出 3 条存量死链（含人工盘点遗漏的 tests-rework 一处），同提交清零；
历史指向今后写提交号不写已删路径。断链暴露时点是提交前 verify 而非产生瞬间——
可接受，提交是所有变更的必经闸口。
约束: lab/ 路径按本地磁盘存在判（verify_repo 本就本地运行）；不带根目录前缀的
裸文件名（如 pg-pitfalls.md）不查——已知盲区，接受。
