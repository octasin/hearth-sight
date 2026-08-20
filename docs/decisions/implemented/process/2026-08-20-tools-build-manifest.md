# Decision: tools/build.py 统一构建 + bin/MANIFEST.toml 出处戳（W3 ① 第二步，余项收官）

Status: implemented

## Problem

bin/ 不进 git，exe/dll 无出处——"这个 injector.exe 是哪个源码状态、什么 SDK 编的"
不可考（迁移计划"exe 无出处问题"）。构建/拷贝/依赖归位此前靠手工 dotnet build +
手工拷贝。另：游戏根目录 config.json（AlphaTool baseUrl+token）从未入 spec。

## Decision

`tools/build.py` 一键链：按序 dotnet build 三工程（Release）→ 按部署单元清空重填
`bin/<单元>/`（enum_extractor/injector 自含 Cecil 等依赖；alphatool 仅
AlphaToolRuntime.dll——部署功能性拆分非工具身份）→ 写 `bin/MANIFEST.toml`：
`source_commit / dirty / sdk / built_at / configuration / units`。**脏工作区不拒绝
构建，标 `dirty = true`**（用户授权拍板：单人仓轻量，dirty+时间戳足够追溯；本次
首跑即真实演示了脏树警告）。冒烟测试清理：smoke_test.cmd 删除（用户不用），
smoke_test.py 留 alphatool/（agent 验注入链用）。alphatool spec 补 config.json
节（游戏根目录、baseUrl+token、仓库无写入方、缺失静默跳过）。W3 余项 12 项全落，
余项卡完成即删。

## Alternatives considered

**拒绝脏树构建。** 改两行快速构建都要先 commit，仪式感大于收益；dirty 标记让
"commit 戳不对应产物"显式可见而非被拒绝。

**MANIFEST 记逐文件哈希。** 部署单元整目录清空重填 + source_commit 已够定位出处，
逐文件哈希是过度工程。

**build 脚本用 cmd/ps1。** 与仓库 Python/uv 栈割裂；build.py 可直接复用 tomli_w。

## Consequences

任何 bin 产物 30 秒可溯源；构建-部署-出处三步一条命令。验证：三工程 Release 构建
零错误、17 文件三单元落位、新 injector.exe --verify 对真实游戏 DLL 通过（exit 0，
读取注入状态正常）、全量 1237 passed 维持。约束: 部署目录清空重填——手工放进
bin/<单元>/ 的私货会被清掉（这正是防拍平混放的意图）。
