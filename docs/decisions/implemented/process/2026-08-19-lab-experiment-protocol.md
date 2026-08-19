# Decision: lab 实验协议——课题制、默认删除、三层依赖

Status: implemented

## Problem

旧 lab 按代码稳定性分层（reference/sandbox/output），但实验的真实组织维度是课题：AI 自然按课题
建目录簇（HearthDb×5、hsdata×5），三层结构被整体绕过，膨胀至 10G；共享 output/ 成为公共垃圾场
（test2/、test_libwebp/）；每实验自配环境正是"uv 难搞"的根源。

## Decision

实验是一等记录单元：`YYYY-MM-DD-<topic>/` + NOTES.md（`## 目的` 必填；写 `## 去留` 必附
`## 验证`）+ 私有 output/。生命周期三出口 promote/archive/discard，**默认删除、保留是例外**。
依赖三层：主环境 `uv run` / PEP 723 内联声明 / 随实验销毁的隔离 pyproject。

## Alternatives considered

**修补旧三层。** 结构与工作流不符时工作流永远赢——判例已死，提示词救不了错的分类维度。

**共享 output/ 加清理规则。** 无主之地没人清理别人的（包括上个会话的自己）垃圾。

**统一实验 venv。** 每实验自配环境正是要消灭的东西；不配才是对的。

## Consequences

放权不再危险：校验堵死已被证明的两种失控（时间戳堆叠、脚本混入）；实验结束必须显式关闭，
膨胀按目录日期可见。外部克隆仓库移 docs/tools/，不入 lab。
