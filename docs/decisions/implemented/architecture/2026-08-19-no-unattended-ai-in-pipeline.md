# Decision: 管线不内嵌无人值守 AI 代码生成

Status: implemented

## Problem

card_text 管线在 C# 变更时无人值守调用 ccb（--permission-mode bypassPermissions）直接改
renderer。UniversalCardTextBuilder（51KB 语法引擎，仅一张卡依赖）使 diff 面积无上限；渲染 diff
只能证"与旧版一致/不一致"，证不了"新逻辑移植对了"——验证者弱于生成者；失败模式最阴险：生成
复杂但能跑的代码，不报错留后患。赌注随游戏复杂度线性上涨，收益封顶于一卡。

## Decision

管线内移除无人值守 AI 代码生成。C# diff 变更分类器（数据类/逻辑类/未知）+ builder_coverage
注册表（ported/fallback/unsupported）：数据类走确定性抽取脚本自动更新表；逻辑类打包移植任务包，
管线正常结束并报告"需人工"；未知与新 builder 一律 fail-closed 停下问。AI 移植在 lab 人机进行，
产出经渲染 diff + 测试 + 评审 promote 进 src。renderer 拆纯移植层（对 C# 保真）与 text_post
特色层（产品化改编）；renderer/.git 快照机制随 ccb 移除而废；card_text_cs 基线 git 保留。

## Alternatives considered

**全内嵌自动修（现状）。** 已证不可持续——引擎级 diff 使每版都在赌整个管线正确性。

**全禁 AI。** 放弃移植上的真实收益；数据类变更交给脚本后 AI 只处理真正需要它的逻辑类。

**保留但加预算/超时/权限收紧。** 不解决验证者弱于生成者的根本问题，只限制单次损失上限。

## Consequences

版本更新常态路径全自动（数据类），逻辑变更是有边界的显式欠账而非全链瘫痪；ccb 总工作量不变，
验收从渲染 diff（弱）升级为人 + diff + 测试（强）。
约束: 数据/逻辑分类是启发式，不确定一律归"未知"——宁可多打扰人，不让误判直通 src。
