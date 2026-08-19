# Decision: tools 收缩为 C# 管线工具链，Python 维护脚本迁 scripts/

Status: implemented

## Problem

tools/ 名下混居三类：C# 管线运行时依赖（enum_extractor/injector/AlphaToolRuntime）、Python 仓库
维护脚本、外部参照。判据"有无 spec/是否长期"分不开前两类。bin/ 两应用与 Cecil 依赖拍平混放
（分不清谁服务谁，版本冲突面）；构建靠手工 cp、exe 无出处（答不出"这个 exe 是哪次源码编的"）；
render.py 引用构建输出目录而非 bin/，"bin 唯一运行时"约定已被自己打破。

## Decision

tools 只留 C# 管线工具链：源码扁平化、injected→alphatool 归位 AlphaToolRuntime.csproj（一工具
一目录自含）、bin 按工具分目录各自携带依赖、build.py 统一构建+拷贝+写 MANIFEST（源码 commit/
时间/SDK）。Python 维护脚本住 scripts/（dsh 惯例）。依赖方向规则：src 只经 bin/ 与文档化 CLI
契约调用工具链；scripts/ 不 import src 也不被 src import。迁移时 tools 原样照抄，重组是 W3
单独改造项。

## Alternatives considered

**A/B 混居，判据写清楚。** 判据仍是主观判断，边界继续靠每次自觉——knowledge 的老路。

**按子系统拆多个顶层。** 三工具共享构建体系/消费者/部署形态，拆散共享约定得不偿失。

**维持现状仅补文档。** 混放的 bin 与无出处的 exe 是实害，文档救不了。

## Consequences

exe 出处可答；Cecil 冲突面消除；游戏根目录 AlphaTool config.json（仓库无写入方）记入 spec
（W3）；render.py 改引 bin/alphatool/（W3）。
