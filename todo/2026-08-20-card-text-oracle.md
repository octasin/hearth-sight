---
type: task
created: 2026-08-20
---
# card-text-oracle：复活 uni_builder_test 为 C# 语义求值 oracle

## 目标

从 docs/_import/lab-old/sandbox/uni_builder_test/ 复活已验证的"反编译源码+Stubs+dotnet"
模式，升格为常驻 oracle：输入 PG 导出的卡数据（raw text×14 locale + tags），
输出全部 builder 的 C# 语义 ground truth，对齐审计从读代码变成 diff 输出；
type 47（UNIVERSAL）随之解封。

## 判据

lab 原型先跑通 5 个代表性 builder（含 31 六槽 + 47 DSL）且 diff 报告可读；
TextUtils/种族串/locale 从 stub 换成 full_cs 真源码；promote 为 tools/ 常驻工具
（挂 build.py 每版重编）；对齐审计卡（2026-08-20）的判据随之机械化。

## 关联

memory reference_lab_dotnet_stubs_for_decompiled_cs.md（stub 配方）与
feedback_pythonnet_dead_end_for_unity_dlls.md（死路勿试）——P4 收割时这两篇进 docs/notes；
todo/2026-08-20-cardtext-alignment-audit.md
